/*=============================================================================
 * MiniC+ Semantic Analyzer, Lexical Scope Resolver, Type Checker &
 * Constant-Folding Optimizer
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

SymEntry g_syms[MAX_SYMS];
int      g_sym_count     = 0;
int      g_sema_errors   = 0;
int      g_sema_warnings = 0;
int      g_folds_applied = 0;

typedef struct {
    int sym_idx;
    int depth;
} ScopeSlot;

static ScopeSlot g_scope_stack[MAX_SYMS];
static int       g_scope_top   = 0;
static int       g_cur_depth   = 0;
static int       g_next_offset = 0;

static void push_scope(void) {
    g_cur_depth++;
}

static void pop_scope(void) {
    while (g_scope_top > 0 && g_scope_stack[g_scope_top - 1].depth == g_cur_depth) {
        g_scope_top--;
    }
    if (g_cur_depth > 0) g_cur_depth--;
}

static int lookup_current_scope(const char *name) {
    for (int i = g_scope_top - 1; i >= 0; i--) {
        if (g_scope_stack[i].depth < g_cur_depth) break;
        if (strcmp(g_syms[g_scope_stack[i].sym_idx].name, name) == 0) {
            return g_scope_stack[i].sym_idx;
        }
    }
    return -1;
}

static int lookup_any_scope(const char *name) {
    for (int i = g_scope_top - 1; i >= 0; i--) {
        if (strcmp(g_syms[g_scope_stack[i].sym_idx].name, name) == 0) {
            return g_scope_stack[i].sym_idx;
        }
    }
    return -1;
}

static void expr_summary(const Node *n, char *buf, size_t cap) {
    if (!n) { snprintf(buf, cap, "none"); return; }
    char l[128], r[128];
    switch (n->kind) {
        case N_INT_LIT:  snprintf(buf, cap, "%lld", n->ival); break;
        case N_DBL_LIT:  snprintf(buf, cap, "%.10g", n->dval); break;
        case N_BOOL_LIT: snprintf(buf, cap, "%s", n->ival ? "true" : "false"); break;
        case N_STR_LIT:  snprintf(buf, cap, "\"%s\"", n->str_val ? n->str_val : ""); break;
        case N_VAR:      snprintf(buf, cap, "%s", n->name); break;
        case N_CAST:
            expr_summary(n->l, l, sizeof(l));
            snprintf(buf, cap, "(%s)(%.96s)", type_name(n->val_type), l);
            break;
        case N_UNARY:
            expr_summary(n->l, l, sizeof(l));
            snprintf(buf, cap, "(%s%.96s)", n->op == OP_NEG ? "-" : (n->op == OP_NOT ? "!" : "+"), l);
            break;
        case N_BIN:
            expr_summary(n->l, l, sizeof(l));
            expr_summary(n->r, r, sizeof(r));
            snprintf(buf, cap, "(%.56s %s %.56s)", l, op_name(n->op), r);
            break;
        default:
            snprintf(buf, cap, "<expr>");
            break;
    }
}

static Node *wrap_cast(Node *expr, ValType target) {
    if (!expr || expr->val_type == TY_ERROR || expr->val_type == target) return expr;
    Node *c = mk_node(N_CAST, expr->line, expr->col);
    c->val_type = target;
    c->l        = expr;
    return c;
}

static int is_const_num(const Node *n) {
    return n && (n->kind == N_INT_LIT || n->kind == N_DBL_LIT || n->kind == N_BOOL_LIT);
}

static double as_const_dbl(const Node *n) {
    if (n->kind == N_DBL_LIT) return n->dval;
    return (double)n->ival;
}

static long long as_const_int(const Node *n) {
    if (n->kind == N_DBL_LIT) return (long long)n->dval;
    return n->ival;
}

static int as_const_bool(const Node *n) {
    if (n->kind == N_DBL_LIT) return n->dval != 0.0;
    return n->ival != 0;
}

static void replace_with_const_int(Node *n, long long v) {
    free_ast(n->l);
    free_ast(n->r);
    n->l = n->r = NULL;
    n->kind     = N_INT_LIT;
    n->val_type = TY_INT;
    n->ival     = v;
    n->dval     = 0.0;
    n->op       = OP_NONE;
    g_folds_applied++;
}

static void replace_with_const_dbl(Node *n, double v) {
    free_ast(n->l);
    free_ast(n->r);
    n->l = n->r = NULL;
    n->kind     = N_DBL_LIT;
    n->val_type = TY_DOUBLE;
    n->dval     = (v == 0.0) ? 0.0 : v;
    n->ival     = 0;
    n->op       = OP_NONE;
    g_folds_applied++;
}

static void replace_with_const_bool(Node *n, int v) {
    free_ast(n->l);
    free_ast(n->r);
    n->l = n->r = NULL;
    n->kind     = N_BOOL_LIT;
    n->val_type = TY_BOOL;
    n->ival     = v ? 1 : 0;
    n->dval     = 0.0;
    n->op       = OP_NONE;
    g_folds_applied++;
}

static Node *coerce_for_target(Node *rhs, ValType target, int line, int col, int enable_opt);

static Node *analyze_expr(Node *n, int enable_opt) {
    if (!n) return NULL;
    switch (n->kind) {
        case N_INT_LIT:
            n->val_type = TY_INT;
            return n;
        case N_DBL_LIT:
            n->val_type = TY_DOUBLE;
            return n;
        case N_BOOL_LIT:
            n->val_type = TY_BOOL;
            return n;
        case N_STR_LIT:
            n->val_type = TY_STRING;
            return n;
        case N_VAR: {
            int idx = lookup_any_scope(n->name);
            if (idx < 0) {
                fprintf(stderr, "  ERR  line %d:%d  semantic error: undeclared identifier '%s'\n",
                        n->line, n->col, n->name);
                g_sema_errors++;
                n->val_type = TY_ERROR;
                return n;
            }
            n->sym_id   = idx;
            n->var_addr = g_syms[idx].addr_8085;
            n->val_type = g_syms[idx].type;
            return n;
        }
        case N_UNARY: {
            n->l = analyze_expr(n->l, enable_opt);
            if (n->l->val_type == TY_ERROR) {
                n->val_type = TY_ERROR;
                return n;
            }
            if (n->op == OP_NOT) {
                n->l        = wrap_cast(n->l, TY_BOOL);
                n->val_type = TY_BOOL;
                if (enable_opt && is_const_num(n->l->kind == N_CAST ? n->l->l : n->l)) {
                    Node *src = (n->l->kind == N_CAST) ? n->l->l : n->l;
                    replace_with_const_bool(n, !as_const_bool(src));
                }
                return n;
            }
            if (n->l->val_type == TY_DOUBLE) {
                n->val_type = TY_DOUBLE;
                if (enable_opt && is_const_num(n->l)) {
                    double v = as_const_dbl(n->l);
                    replace_with_const_dbl(n, n->op == OP_NEG ? -v : v);
                }
            } else {
                n->l        = wrap_cast(n->l, TY_INT);
                n->val_type = TY_INT;
                if (enable_opt && is_const_num(n->l->kind == N_CAST ? n->l->l : n->l)) {
                    Node *src = (n->l->kind == N_CAST) ? n->l->l : n->l;
                    long long v = as_const_int(src);
                    replace_with_const_int(n, n->op == OP_NEG ? -v : v);
                }
            }
            return n;
        }
        case N_BIN: {
            n->l = analyze_expr(n->l, enable_opt);
            n->r = analyze_expr(n->r, enable_opt);
            if (n->l->val_type == TY_ERROR || n->r->val_type == TY_ERROR) {
                n->val_type = TY_ERROR;
                return n;
            }

            if (n->op == OP_AND || n->op == OP_OR) {
                n->l        = wrap_cast(n->l, TY_BOOL);
                n->r        = wrap_cast(n->r, TY_BOOL);
                n->val_type = TY_BOOL;
                if (enable_opt && is_const_num(n->l) && is_const_num(n->r)) {
                    int b1 = as_const_bool(n->l);
                    int b2 = as_const_bool(n->r);
                    replace_with_const_bool(n, n->op == OP_AND ? (b1 && b2) : (b1 || b2));
                }
                return n;
            }

            if (n->op == OP_MOD) {
                if (n->l->val_type == TY_DOUBLE || n->r->val_type == TY_DOUBLE) {
                    fprintf(stderr, "  ERR  line %d:%d  semantic error: operator '%%' requires integer operands (got '%s' and '%s')\n",
                            n->line, n->col, type_name(n->l->val_type), type_name(n->r->val_type));
                    g_sema_errors++;
                    n->val_type = TY_ERROR;
                    return n;
                }
                n->l        = wrap_cast(n->l, TY_INT);
                n->r        = wrap_cast(n->r, TY_INT);
                n->val_type = TY_INT;
                if (enable_opt && is_const_num(n->l) && is_const_num(n->r) && as_const_int(n->r) != 0) {
                    replace_with_const_int(n, as_const_int(n->l) % as_const_int(n->r));
                }
                return n;
            }

            int is_rel = (n->op == OP_LT || n->op == OP_LE || n->op == OP_GT ||
                          n->op == OP_GE || n->op == OP_EQ || n->op == OP_NE);

            ValType common = (n->l->val_type == TY_DOUBLE || n->r->val_type == TY_DOUBLE)
                             ? TY_DOUBLE : TY_INT;
            n->l = coerce_for_target(n->l, common, n->line, n->col, enable_opt);
            n->r = coerce_for_target(n->r, common, n->line, n->col, enable_opt);

            if (is_rel) {
                n->val_type = TY_BOOL;
                if (enable_opt && is_const_num(n->l) && is_const_num(n->r)) {
                    int res = 0;
                    if (common == TY_DOUBLE) {
                        double a = as_const_dbl(n->l), b = as_const_dbl(n->r);
                        switch (n->op) {
                            case OP_LT: res = a < b;  break;
                            case OP_LE: res = a <= b; break;
                            case OP_GT: res = a > b;  break;
                            case OP_GE: res = a >= b; break;
                            case OP_EQ: res = a == b; break;
                            case OP_NE: res = a != b; break;
                            default: break;
                        }
                    } else {
                        long long a = as_const_int(n->l), b = as_const_int(n->r);
                        switch (n->op) {
                            case OP_LT: res = a < b;  break;
                            case OP_LE: res = a <= b; break;
                            case OP_GT: res = a > b;  break;
                            case OP_GE: res = a >= b; break;
                            case OP_EQ: res = a == b; break;
                            case OP_NE: res = a != b; break;
                            default: break;
                        }
                    }
                    replace_with_const_bool(n, res);
                }
                return n;
            }

            /* Arithmetic + - * / */
            n->val_type = common;
            if (enable_opt && is_const_num(n->l) && is_const_num(n->r)) {
                if (common == TY_DOUBLE) {
                    double a = as_const_dbl(n->l), b = as_const_dbl(n->r);
                    if (n->op == OP_DIV && b == 0.0) return n;
                    double out = 0.0;
                    switch (n->op) {
                        case OP_ADD: out = a + b; break;
                        case OP_SUB: out = a - b; break;
                        case OP_MUL: out = a * b; break;
                        case OP_DIV: out = a / b; break;
                        default: break;
                    }
                    replace_with_const_dbl(n, out);
                } else {
                    long long a = as_const_int(n->l), b = as_const_int(n->r);
                    if (n->op == OP_DIV && b == 0) return n;
                    long long out = 0;
                    switch (n->op) {
                        case OP_ADD: out = a + b; break;
                        case OP_SUB: out = a - b; break;
                        case OP_MUL: out = a * b; break;
                        case OP_DIV: out = a / b; break;
                        default: break;
                    }
                    replace_with_const_int(n, out);
                }
            }
            return n;
        }
        default:
            return n;
    }
}

static Node *coerce_for_target(Node *rhs, ValType target, int line, int col, int enable_opt) {
    if (!rhs || rhs->val_type == TY_ERROR) return rhs;
    if (target == TY_INT && rhs->val_type == TY_DOUBLE) {
        fprintf(stderr, "  WARN line %d:%d  implicit narrowing conversion from 'double' to 'int'\n",
                line, col);
        g_sema_warnings++;
    }
    Node *casted = wrap_cast(rhs, target);
    if (enable_opt && casted->kind == N_CAST && is_const_num(casted->l)) {
        Node *inner = casted->l;
        if (target == TY_DOUBLE) {
            double v = as_const_dbl(inner);
            replace_with_const_dbl(casted, v);
        } else if (target == TY_INT) {
            long long v = as_const_int(inner);
            replace_with_const_int(casted, v);
        } else if (target == TY_BOOL) {
            int v = as_const_bool(inner);
            replace_with_const_bool(casted, v);
        }
    }
    return casted;
}

static void analyze_stmt_list(Node *list, int enable_opt);

static void analyze_stmt(Node *n, int enable_opt) {
    if (!n) return;
    switch (n->kind) {
        case N_BLOCK:
            push_scope();
            analyze_stmt_list(n->body, enable_opt);
            pop_scope();
            break;

        case N_DECL: {
            if (lookup_current_scope(n->name) >= 0) {
                fprintf(stderr, "  ERR  line %d:%d  semantic error: redeclaration of '%s' in same scope\n",
                        n->line, n->col, n->name);
                g_sema_errors++;
                if (n->init) n->init = analyze_expr(n->init, enable_opt);
                break;
            }
            if (g_sym_count >= MAX_SYMS) {
                fprintf(stderr, "  ERR  line %d:%d  symbol table capacity exceeded\n", n->line, n->col);
                g_sema_errors++;
                break;
            }
            if (n->init) {
                n->init = analyze_expr(n->init, enable_opt);
                n->init = coerce_for_target(n->init, n->decl_type, n->line, n->col, enable_opt);
            }
            int idx = g_sym_count++;
            SymEntry *s = &g_syms[idx];
            memset(s, 0, sizeof(*s));
            s->id          = idx;
            snprintf(s->name, sizeof(s->name), "%s", n->name);
            s->type        = n->decl_type;
            s->scope_depth = g_cur_depth;
            s->line        = n->line;
            s->addr_8085   = VAR_BASE_8085 + g_next_offset;
            g_next_offset += (n->decl_type == TY_DOUBLE) ? 8 : 1;
            s->has_init    = (n->init != NULL);
            if (n->init) expr_summary(n->init, s->init_desc, sizeof(s->init_desc));
            else         snprintf(s->init_desc, sizeof(s->init_desc), "default 0");

            g_scope_stack[g_scope_top].sym_idx = idx;
            g_scope_stack[g_scope_top].depth   = g_cur_depth;
            g_scope_top++;

            n->sym_id   = idx;
            n->var_addr = s->addr_8085;
            n->val_type = n->decl_type;
            break;
        }

        case N_ASSIGN: {
            int idx = lookup_any_scope(n->name);
            if (idx < 0) {
                fprintf(stderr, "  ERR  line %d:%d  semantic error: assignment to undeclared identifier '%s'\n",
                        n->line, n->col, n->name);
                g_sema_errors++;
                n->val_type = TY_ERROR;
                if (n->l) n->l = analyze_expr(n->l, enable_opt);
                break;
            }
            n->sym_id   = idx;
            n->var_addr = g_syms[idx].addr_8085;
            n->val_type = g_syms[idx].type;
            n->l        = analyze_expr(n->l, enable_opt);
            n->l        = coerce_for_target(n->l, g_syms[idx].type, n->line, n->col, enable_opt);
            break;
        }

        case N_PRINT: {
            for (Node *arg = n->args; arg; arg = arg->next) {
                if (arg->kind != N_STR_LIT) {
                    /* Analyze in-place while preserving arg->next chain */
                    Node *saved_next = arg->next;
                    arg->next = NULL;
                    Node *res = analyze_expr(arg, enable_opt);
                    if (res != arg) *arg = *res;
                    arg->next = saved_next;
                }
            }
            break;
        }

        case N_IF:
            n->cond = analyze_expr(n->cond, enable_opt);
            n->cond = wrap_cast(n->cond, TY_BOOL);
            analyze_stmt(n->then_b, enable_opt);
            if (n->else_b) analyze_stmt(n->else_b, enable_opt);
            break;

        case N_WHILE:
            n->cond = analyze_expr(n->cond, enable_opt);
            n->cond = wrap_cast(n->cond, TY_BOOL);
            analyze_stmt(n->body, enable_opt);
            break;

        default:
            break;
    }
}

static void analyze_stmt_list(Node *list, int enable_opt) {
    for (Node *cur = list; cur; cur = cur->next) {
        analyze_stmt(cur, enable_opt);
    }
}

int analyze_program(Node *root, int enable_opt) {
    g_sym_count     = 0;
    g_sema_errors   = 0;
    g_sema_warnings = 0;
    g_folds_applied = 0;
    g_scope_top     = 0;
    g_cur_depth     = 0;
    g_next_offset   = 0;

    if (!root) return 0;
    analyze_stmt_list(root->body, enable_opt);
    return g_sema_errors;
}

static void print_node(const Node *n, const char *prefix, int last) {
    if (!n) return;
    char sub[256];
    snprintf(sub, sizeof(sub), "%s%s", prefix, last ? "    " : "|   ");
    const char *branch = last ? "`" : "|";

    switch (n->kind) {
        case N_BLOCK:
            printf("%s%s-- BLOCK (line %d)\n", prefix, branch, n->line);
            for (const Node *c = n->body; c; c = c->next) {
                print_node(c, sub, c->next == NULL);
            }
            break;
        case N_DECL:
            printf("%s%s-- DECL %s '%s' @ %04XH (line %d, %s)\n",
                   prefix, branch, type_name(n->decl_type), n->name,
                   n->var_addr, n->line, n->init ? "initialized" : "default 0");
            if (n->init) print_node(n->init, sub, 1);
            break;
        case N_ASSIGN:
            printf("%s%s-- ASSIGN '%s' [%s] @ %04XH (line %d)\n",
                   prefix, branch, n->name, type_name(n->val_type), n->var_addr, n->line);
            if (n->l) print_node(n->l, sub, 1);
            break;
        case N_PRINT:
            printf("%s%s-- PRINT (line %d)\n", prefix, branch, n->line);
            for (const Node *a = n->args; a; a = a->next) {
                print_node(a, sub, a->next == NULL);
            }
            break;
        case N_IF:
            printf("%s%s-- IF (line %d)\n", prefix, branch, n->line);
            print_node(n->cond, sub, 0);
            print_node(n->then_b, sub, n->else_b == NULL);
            if (n->else_b) print_node(n->else_b, sub, 1);
            break;
        case N_WHILE:
            printf("%s%s-- WHILE (line %d)\n", prefix, branch, n->line);
            print_node(n->cond, sub, 0);
            print_node(n->body, sub, 1);
            break;
        case N_CAST:
            printf("%s%s-- CAST -> %s\n", prefix, branch, type_name(n->val_type));
            print_node(n->l, sub, 1);
            break;
        case N_UNARY:
            printf("%s%s-- UNARY %s : %s\n", prefix, branch, op_name(n->op), type_name(n->val_type));
            print_node(n->l, sub, 1);
            break;
        case N_BIN:
            printf("%s%s-- BIN %s : %s\n", prefix, branch, op_name(n->op), type_name(n->val_type));
            print_node(n->l, sub, 0);
            print_node(n->r, sub, 1);
            break;
        case N_VAR:
            printf("%s%s-- VAR '%s' : %s\n", prefix, branch, n->name, type_name(n->val_type));
            break;
        case N_INT_LIT:
            printf("%s%s-- INT %lld\n", prefix, branch, n->ival);
            break;
        case N_DBL_LIT:
            printf("%s%s-- DOUBLE %.10g\n", prefix, branch, n->dval);
            break;
        case N_BOOL_LIT:
            printf("%s%s-- BOOL %s\n", prefix, branch, n->ival ? "true" : "false");
            break;
        case N_STR_LIT:
            printf("%s%s-- STR \"%s\"\n", prefix, branch, n->str_val ? n->str_val : "");
            break;
        default:
            break;
    }
}

void print_ast(const Node *root) {
    printf("\n========================================================================================\n");
    printf("                     TYPED ABSTRACT SYNTAX TREE (With Implicit Casts)\n");
    printf("========================================================================================\n");
    if (!root || !root->body) {
        printf(" (empty program)\n");
        return;
    }
    printf("PROGRAM\n");
    for (const Node *c = root->body; c; c = c->next) {
        print_node(c, "", c->next == NULL);
    }
}

void print_symbol_table(void) {
    printf("\n========================================================================================\n");
    printf("                    MINIC+ SYMBOL TABLE (Scoped Types + Live Runtime State)\n");
    printf("========================================================================================\n");
    printf(" %-3s | %-4s | %-5s | %-12s | %-6s | %-7s | %-22s | %s\n",
           "ID", "Line", "Scope", "Name", "Type", "Addr", "Initializer", "Final Value");
    printf("----------------------------------------------------------------------------------------\n");
    if (g_sym_count == 0) {
        printf(" (no variables declared)\n");
    } else {
        for (int i = 0; i < g_sym_count; i++) {
            const SymEntry *s = &g_syms[i];
            char valbuf[64] = "<unexecuted>";
            if (s->runtime_set) {
                if (s->type == TY_DOUBLE) {
                    double dv = (s->runtime_d == 0.0) ? 0.0 : s->runtime_d;
                    snprintf(valbuf, sizeof(valbuf), "%.10g", dv);
                } else if (s->type == TY_BOOL) {
                    snprintf(valbuf, sizeof(valbuf), "%s", s->runtime_i ? "true" : "false");
                } else {
                    snprintf(valbuf, sizeof(valbuf), "%lld", s->runtime_i);
                }
            }
            printf(" %-3d | %-4d | %-5d | %-12s | %-6s | %04XH  | %-22.22s | %s\n",
                   s->id, s->line, s->scope_depth, s->name, type_name(s->type),
                   s->addr_8085, s->init_desc, valbuf);
        }
    }
    printf("----------------------------------------------------------------------------------------\n");
}
