/*=============================================================================
 * MiniC+ Three-Address Code (TAC) IR Generator & Execution Virtual Machine
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

#define MAX_VM_SLOTS 8192
#define MAX_VM_STEPS 1000000

typedef struct {
    int       is_sym;
    int       id;
    ValType   type;
} Operand;

static TacProgram *g_ir = NULL;

static int new_temp(void) {
    return g_ir->num_temps++;
}

static int new_label(void) {
    return g_ir->num_labels++;
}

static void emit(TacOp op, int dst_sym, int dst,
                 int s1_sym, int s1, int s2_sym, int s2,
                 long long ii, double id, const char *is, int lbl, int line) {
    if (g_ir->count >= MAX_TAC) {
        fprintf(stderr, "[IR] TAC buffer capacity exceeded\n");
        exit(1);
    }
    TacInstr *ins = &g_ir->code[g_ir->count++];
    memset(ins, 0, sizeof(*ins));
    ins->op         = op;
    ins->dst_is_sym = dst_sym;
    ins->dst        = dst;
    ins->src1_is_sym = s1_sym;
    ins->src1       = s1;
    ins->src2_is_sym = s2_sym;
    ins->src2       = s2;
    ins->imm_i      = ii;
    ins->imm_d      = id;
    ins->imm_s      = is ? strdup(is) : NULL;
    ins->label      = lbl;
    ins->line       = line;
}

static Operand gen_expr(const Node *n) {
    Operand out = {0, -1, n->val_type};
    switch (n->kind) {
        case N_INT_LIT: {
            int t = new_temp();
            emit(TAC_LOAD_INT, 0, t, 2, 0, -1, 0, n->ival, 0.0, NULL, -1, n->line);
            out.id = t; out.type = TY_INT;
            return out;
        }
        case N_DBL_LIT: {
            int t = new_temp();
            emit(TAC_LOAD_DBL, 0, t, 2, 0, -1, 0, 0, n->dval, NULL, -1, n->line);
            out.id = t; out.type = TY_DOUBLE;
            return out;
        }
        case N_BOOL_LIT: {
            int t = new_temp();
            emit(TAC_LOAD_BOOL, 0, t, 2, 0, -1, 0, n->ival ? 1 : 0, 0.0, NULL, -1, n->line);
            out.id = t; out.type = TY_BOOL;
            return out;
        }
        case N_VAR: {
            int t = new_temp();
            emit(TAC_LOAD_VAR, 0, t, 1, n->sym_id, -1, 0, 0, 0.0, NULL, -1, n->line);
            out.id = t; out.type = n->val_type;
            return out;
        }
        case N_CAST: {
            Operand src = gen_expr(n->l);
            if (src.type == n->val_type) return src;
            int t = new_temp();
            TacOp cop = TAC_NOP;
            if (src.type == TY_INT && n->val_type == TY_DOUBLE) cop = TAC_I2D;
            else if (src.type == TY_DOUBLE && n->val_type == TY_INT) cop = TAC_D2I;
            else if (src.type == TY_BOOL && n->val_type == TY_INT) cop = TAC_B2I;
            else if (src.type == TY_BOOL && n->val_type == TY_DOUBLE) cop = TAC_B2D;
            else if (src.type == TY_INT && n->val_type == TY_BOOL) cop = TAC_I2B;
            else if (src.type == TY_DOUBLE && n->val_type == TY_BOOL) cop = TAC_D2B;
            emit(cop, 0, t, src.is_sym, src.id, -1, 0, 0, 0.0, NULL, -1, n->line);
            out.id = t; out.type = n->val_type;
            return out;
        }
        case N_UNARY: {
            Operand src = gen_expr(n->l);
            if (n->op == OP_POS) return src;
            int t = new_temp();
            TacOp uop = (n->op == OP_NOT) ? TAC_NOT
                        : (n->val_type == TY_DOUBLE ? TAC_NEG_D : TAC_NEG_I);
            emit(uop, 0, t, src.is_sym, src.id, -1, 0, 0, 0.0, NULL, -1, n->line);
            out.id = t; out.type = n->val_type;
            return out;
        }
        case N_BIN: {
            if (n->op == OP_AND || n->op == OP_OR) {
                int t = new_temp();
                int l_short = new_label();
                int l_end   = new_label();
                Operand lhs = gen_expr(n->l);
                if (n->op == OP_AND) {
                    emit(TAC_JZ, -1, 0, lhs.is_sym, lhs.id, -1, 0, 0, 0.0, NULL, l_short, n->line);
                    Operand rhs = gen_expr(n->r);
                    emit(TAC_I2B, 0, t, rhs.is_sym, rhs.id, -1, 0, 0, 0.0, NULL, -1, n->line);
                    emit(TAC_JMP, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
                    emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_short, n->line);
                    emit(TAC_LOAD_BOOL, 0, t, 2, 0, -1, 0, 0, 0.0, NULL, -1, n->line);
                    emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
                } else {
                    int l_eval_rhs = new_label();
                    emit(TAC_JZ, -1, 0, lhs.is_sym, lhs.id, -1, 0, 0, 0.0, NULL, l_eval_rhs, n->line);
                    emit(TAC_LOAD_BOOL, 0, t, 2, 0, -1, 0, 1, 0.0, NULL, -1, n->line);
                    emit(TAC_JMP, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
                    emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_eval_rhs, n->line);
                    Operand rhs = gen_expr(n->r);
                    emit(TAC_I2B, 0, t, rhs.is_sym, rhs.id, -1, 0, 0, 0.0, NULL, -1, n->line);
                    emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
                }
                out.id = t; out.type = TY_BOOL;
                return out;
            }

            Operand lhs = gen_expr(n->l);
            Operand rhs = gen_expr(n->r);
            int t = new_temp();
            int is_dbl = (lhs.type == TY_DOUBLE || rhs.type == TY_DOUBLE);
            TacOp bop = TAC_NOP;
            switch (n->op) {
                case OP_ADD: bop = is_dbl ? TAC_ADD_D : TAC_ADD_I; break;
                case OP_SUB: bop = is_dbl ? TAC_SUB_D : TAC_SUB_I; break;
                case OP_MUL: bop = is_dbl ? TAC_MUL_D : TAC_MUL_I; break;
                case OP_DIV: bop = is_dbl ? TAC_DIV_D : TAC_DIV_I; break;
                case OP_MOD: bop = TAC_MOD_I; break;
                case OP_LT:  bop = is_dbl ? TAC_LT_D : TAC_LT_I; break;
                case OP_LE:  bop = is_dbl ? TAC_LE_D : TAC_LE_I; break;
                case OP_GT:  bop = is_dbl ? TAC_GT_D : TAC_GT_I; break;
                case OP_GE:  bop = is_dbl ? TAC_GE_D : TAC_GE_I; break;
                case OP_EQ:  bop = is_dbl ? TAC_EQ_D : TAC_EQ_I; break;
                case OP_NE:  bop = is_dbl ? TAC_NE_D : TAC_NE_I; break;
                default: break;
            }
            emit(bop, 0, t, lhs.is_sym, lhs.id, rhs.is_sym, rhs.id, 0, 0.0, NULL, -1, n->line);
            out.id = t; out.type = n->val_type;
            return out;
        }
        default:
            return out;
    }
}

static void gen_stmt(const Node *n) {
    if (!n) return;
    switch (n->kind) {
        case N_BLOCK:
            for (const Node *c = n->body; c; c = c->next) gen_stmt(c);
            break;

        case N_DECL: {
            if (n->init) {
                Operand v = gen_expr(n->init);
                emit(TAC_STORE_VAR, 1, n->sym_id, v.is_sym, v.id, -1, 0, 0, 0.0, NULL, -1, n->line);
            } else {
                int t = new_temp();
                if (n->decl_type == TY_DOUBLE) {
                    emit(TAC_LOAD_DBL, 0, t, 2, 0, -1, 0, 0, 0.0, NULL, -1, n->line);
                } else {
                    emit(TAC_LOAD_INT, 0, t, 2, 0, -1, 0, 0, 0.0, NULL, -1, n->line);
                }
                emit(TAC_STORE_VAR, 1, n->sym_id, 0, t, -1, 0, 0, 0.0, NULL, -1, n->line);
            }
            break;
        }

        case N_ASSIGN: {
            Operand v = gen_expr(n->l);
            emit(TAC_STORE_VAR, 1, n->sym_id, v.is_sym, v.id, -1, 0, 0, 0.0, NULL, -1, n->line);
            break;
        }

        case N_PRINT: {
            int first = 1;
            for (const Node *a = n->args; a; a = a->next) {
                if (!first) {
                    emit(TAC_PRINT_SPACE, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, -1, n->line);
                }
                first = 0;
                if (a->kind == N_STR_LIT) {
                    emit(TAC_PRINT_STR, -1, 0, 2, 0, -1, 0, 0, 0.0, a->str_val, -1, n->line);
                } else {
                    Operand v = gen_expr(a);
                    TacOp pop = (v.type == TY_DOUBLE) ? TAC_PRINT_DBL
                                : (v.type == TY_BOOL ? TAC_PRINT_BOOL : TAC_PRINT_INT);
                    emit(pop, -1, 0, v.is_sym, v.id, -1, 0, 0, 0.0, NULL, -1, n->line);
                }
            }
            emit(TAC_PRINT_NL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, -1, n->line);
            break;
        }

        case N_IF: {
            Operand cond = gen_expr(n->cond);
            if (n->else_b) {
                int l_else = new_label();
                int l_end  = new_label();
                emit(TAC_JZ, -1, 0, cond.is_sym, cond.id, -1, 0, 0, 0.0, NULL, l_else, n->line);
                gen_stmt(n->then_b);
                emit(TAC_JMP, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
                emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_else, n->line);
                gen_stmt(n->else_b);
                emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
            } else {
                int l_end = new_label();
                emit(TAC_JZ, -1, 0, cond.is_sym, cond.id, -1, 0, 0, 0.0, NULL, l_end, n->line);
                gen_stmt(n->then_b);
                emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_end, n->line);
            }
            break;
        }

        case N_WHILE: {
            int l_head = new_label();
            int l_exit = new_label();
            emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_head, n->line);
            Operand cond = gen_expr(n->cond);
            emit(TAC_JZ, -1, 0, cond.is_sym, cond.id, -1, 0, 0, 0.0, NULL, l_exit, n->line);
            gen_stmt(n->body);
            emit(TAC_JMP, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_head, n->line);
            emit(TAC_LABEL, -1, 0, -1, 0, -1, 0, 0, 0.0, NULL, l_exit, n->line);
            break;
        }

        default:
            break;
    }
}

void generate_tac(const Node *root, TacProgram *prog) {
    memset(prog, 0, sizeof(*prog));
    g_ir = prog;
    if (root) gen_stmt(root);
}

static const char *tac_bin_sym(TacOp op) {
    switch (op) {
        case TAC_ADD_I: case TAC_ADD_D: return "+";
        case TAC_SUB_I: case TAC_SUB_D: return "-";
        case TAC_MUL_I: case TAC_MUL_D: return "*";
        case TAC_DIV_I: case TAC_DIV_D: return "/";
        case TAC_MOD_I: return "%";
        case TAC_LT_I:  case TAC_LT_D:  return "<";
        case TAC_LE_I:  case TAC_LE_D:  return "<=";
        case TAC_GT_I:  case TAC_GT_D:  return ">";
        case TAC_GE_I:  case TAC_GE_D:  return ">=";
        case TAC_EQ_I:  case TAC_EQ_D:  return "==";
        case TAC_NE_I:  case TAC_NE_D:  return "!=";
        default: return "?";
    }
}

void print_tac(const TacProgram *prog) {
    printf("\n========================================================================================\n");
    printf("                     THREE-ADDRESS CODE (TAC) INTERMEDIATE REPRESENTATION\n");
    printf("========================================================================================\n");
    if (prog->count == 0) {
        printf(" (no IR instructions)\n");
        return;
    }
    for (int i = 0; i < prog->count; i++) {
        const TacInstr *in = &prog->code[i];
        printf(" %3d | ", i);
        switch (in->op) {
            case TAC_LABEL:       printf("L%d:\n", in->label); break;
            case TAC_JMP:         printf("    goto L%d\n", in->label); break;
            case TAC_JZ:          printf("    if_false t%d goto L%d\n", in->src1, in->label); break;
            case TAC_LOAD_INT:    printf("    t%d = %lld\n", in->dst, in->imm_i); break;
            case TAC_LOAD_DBL:    printf("    t%d = %.10g\n", in->dst, in->imm_d); break;
            case TAC_LOAD_BOOL:   printf("    t%d = %s\n", in->dst, in->imm_i ? "true" : "false"); break;
            case TAC_LOAD_VAR:    printf("    t%d = %s#%d\n", in->dst, g_syms[in->src1].name, in->src1); break;
            case TAC_STORE_VAR:   printf("    %s#%d = t%d\n", g_syms[in->dst].name, in->dst, in->src1); break;
            case TAC_I2D:         printf("    t%d = int_to_double t%d\n", in->dst, in->src1); break;
            case TAC_D2I:         printf("    t%d = double_to_int t%d\n", in->dst, in->src1); break;
            case TAC_B2I:         printf("    t%d = bool_to_int t%d\n", in->dst, in->src1); break;
            case TAC_B2D:         printf("    t%d = bool_to_double t%d\n", in->dst, in->src1); break;
            case TAC_I2B:         printf("    t%d = int_to_bool t%d\n", in->dst, in->src1); break;
            case TAC_D2B:         printf("    t%d = double_to_bool t%d\n", in->dst, in->src1); break;
            case TAC_NEG_I:       printf("    t%d = -i t%d\n", in->dst, in->src1); break;
            case TAC_NEG_D:       printf("    t%d = -d t%d\n", in->dst, in->src1); break;
            case TAC_NOT:         printf("    t%d = !t%d\n", in->dst, in->src1); break;
            case TAC_PRINT_INT:   printf("    print_int t%d\n", in->src1); break;
            case TAC_PRINT_DBL:   printf("    print_dbl t%d\n", in->src1); break;
            case TAC_PRINT_BOOL:  printf("    print_bool t%d\n", in->src1); break;
            case TAC_PRINT_STR:   printf("    print_str \"%s\"\n", in->imm_s ? in->imm_s : ""); break;
            case TAC_PRINT_SPACE: printf("    print_space\n"); break;
            case TAC_PRINT_NL:    printf("    print_nl\n"); break;
            default:
                printf("    t%d = t%d %s t%d\n", in->dst, in->src1, tac_bin_sym(in->op), in->src2);
                break;
        }
    }
    printf("========================================================================================\n");
}

typedef struct {
    long long i;
    double    d;
} VmSlot;

int execute_tac_vm(const TacProgram *prog, int trace_steps, int quiet_output) {
    if (prog->num_temps > MAX_VM_SLOTS) {
        fprintf(stderr, "[VM] Too many temporaries (%d)\n", prog->num_temps);
        return 1;
    }
    VmSlot *temps = (VmSlot *)calloc((size_t)(prog->num_temps + 1), sizeof(VmSlot));
    VmSlot *vars  = (VmSlot *)calloc((size_t)(g_sym_count + 1), sizeof(VmSlot));
    int    *lbl_pc = (int *)malloc((size_t)(prog->num_labels + 1) * sizeof(int));
    if (!temps || !vars || !lbl_pc) {
        fprintf(stderr, "[VM] Out of memory\n");
        free(temps); free(vars); free(lbl_pc);
        return 1;
    }

    for (int i = 0; i <= prog->num_labels; i++) lbl_pc[i] = -1;
    for (int pc = 0; pc < prog->count; pc++) {
        if (prog->code[pc].op == TAC_LABEL) {
            lbl_pc[prog->code[pc].label] = pc;
        }
    }

    if (!quiet_output) {
        printf("\n========================================================================================\n");
        printf("                            PROGRAM RUNTIME OUTPUT (TAC VM)\n");
        printf("========================================================================================\n");
    }

    int pc = 0;
    int steps = 0;
    int err = 0;
    while (pc < prog->count) {
        if (++steps > MAX_VM_STEPS) {
            fprintf(stderr, "\n[Runtime Error] Step limit (%d) exceeded — possible infinite loop\n", MAX_VM_STEPS);
            err = 1;
            break;
        }
        const TacInstr *in = &prog->code[pc];
        if (trace_steps) {
            fprintf(stderr, "[VM step=%d pc=%d op=%d]\n", steps, pc, in->op);
        }
        switch (in->op) {
            case TAC_NOP:
            case TAC_LABEL:
                pc++;
                break;
            case TAC_JMP:
                pc = lbl_pc[in->label];
                break;
            case TAC_JZ:
                if (temps[in->src1].i == 0) pc = lbl_pc[in->label];
                else pc++;
                break;
            case TAC_LOAD_INT:
            case TAC_LOAD_BOOL:
                temps[in->dst].i = in->imm_i;
                pc++;
                break;
            case TAC_LOAD_DBL:
                temps[in->dst].d = in->imm_d;
                pc++;
                break;
            case TAC_LOAD_VAR:
                temps[in->dst] = vars[in->src1];
                pc++;
                break;
            case TAC_STORE_VAR:
                vars[in->dst] = temps[in->src1];
                g_syms[in->dst].runtime_set = 1;
                g_syms[in->dst].runtime_i   = vars[in->dst].i;
                g_syms[in->dst].runtime_d   = vars[in->dst].d;
                pc++;
                break;
            case TAC_I2D:
            case TAC_B2D:
                temps[in->dst].d = (double)temps[in->src1].i;
                pc++;
                break;
            case TAC_D2I:
                temps[in->dst].i = (long long)temps[in->src1].d;
                pc++;
                break;
            case TAC_B2I:
                temps[in->dst].i = temps[in->src1].i ? 1 : 0;
                pc++;
                break;
            case TAC_I2B:
                temps[in->dst].i = (temps[in->src1].i != 0) ? 1 : 0;
                pc++;
                break;
            case TAC_D2B:
                temps[in->dst].i = (temps[in->src1].d != 0.0) ? 1 : 0;
                pc++;
                break;
            case TAC_NEG_I:
                temps[in->dst].i = -temps[in->src1].i;
                pc++;
                break;
            case TAC_NEG_D:
                temps[in->dst].d = -temps[in->src1].d;
                pc++;
                break;
            case TAC_NOT:
                temps[in->dst].i = (temps[in->src1].i == 0) ? 1 : 0;
                pc++;
                break;
            case TAC_ADD_I: temps[in->dst].i = temps[in->src1].i + temps[in->src2].i; pc++; break;
            case TAC_SUB_I: temps[in->dst].i = temps[in->src1].i - temps[in->src2].i; pc++; break;
            case TAC_MUL_I: temps[in->dst].i = temps[in->src1].i * temps[in->src2].i; pc++; break;
            case TAC_DIV_I:
                if (temps[in->src2].i == 0) {
                    fprintf(stderr, "\n[Runtime Error] Line %d: integer division by zero\n", in->line);
                    err = 1;
                } else {
                    temps[in->dst].i = temps[in->src1].i / temps[in->src2].i;
                    pc++;
                }
                break;
            case TAC_MOD_I:
                if (temps[in->src2].i == 0) {
                    fprintf(stderr, "\n[Runtime Error] Line %d: integer modulo by zero\n", in->line);
                    err = 1;
                } else {
                    temps[in->dst].i = temps[in->src1].i % temps[in->src2].i;
                    pc++;
                }
                break;
            case TAC_ADD_D: temps[in->dst].d = temps[in->src1].d + temps[in->src2].d; pc++; break;
            case TAC_SUB_D: temps[in->dst].d = temps[in->src1].d - temps[in->src2].d; pc++; break;
            case TAC_MUL_D: temps[in->dst].d = temps[in->src1].d * temps[in->src2].d; pc++; break;
            case TAC_DIV_D:
                if (temps[in->src2].d == 0.0) {
                    fprintf(stderr, "\n[Runtime Error] Line %d: floating-point division by zero\n", in->line);
                    err = 1;
                } else {
                    temps[in->dst].d = temps[in->src1].d / temps[in->src2].d;
                    pc++;
                }
                break;
            case TAC_LT_I: temps[in->dst].i = temps[in->src1].i <  temps[in->src2].i; pc++; break;
            case TAC_LE_I: temps[in->dst].i = temps[in->src1].i <= temps[in->src2].i; pc++; break;
            case TAC_GT_I: temps[in->dst].i = temps[in->src1].i >  temps[in->src2].i; pc++; break;
            case TAC_GE_I: temps[in->dst].i = temps[in->src1].i >= temps[in->src2].i; pc++; break;
            case TAC_EQ_I: temps[in->dst].i = temps[in->src1].i == temps[in->src2].i; pc++; break;
            case TAC_NE_I: temps[in->dst].i = temps[in->src1].i != temps[in->src2].i; pc++; break;
            case TAC_LT_D: temps[in->dst].i = temps[in->src1].d <  temps[in->src2].d; pc++; break;
            case TAC_LE_D: temps[in->dst].i = temps[in->src1].d <= temps[in->src2].d; pc++; break;
            case TAC_GT_D: temps[in->dst].i = temps[in->src1].d >  temps[in->src2].d; pc++; break;
            case TAC_GE_D: temps[in->dst].i = temps[in->src1].d >= temps[in->src2].d; pc++; break;
            case TAC_EQ_D: temps[in->dst].i = temps[in->src1].d == temps[in->src2].d; pc++; break;
            case TAC_NE_D: temps[in->dst].i = temps[in->src1].d != temps[in->src2].d; pc++; break;
            case TAC_PRINT_INT:
                printf("%lld", temps[in->src1].i);
                pc++;
                break;
            case TAC_PRINT_DBL: {
                double dv = (temps[in->src1].d == 0.0) ? 0.0 : temps[in->src1].d;
                printf("%.10g", dv);
                pc++;
                break;
            }
            case TAC_PRINT_BOOL:
                printf("%s", temps[in->src1].i ? "true" : "false");
                pc++;
                break;
            case TAC_PRINT_STR:
                printf("%s", in->imm_s ? in->imm_s : "");
                pc++;
                break;
            case TAC_PRINT_SPACE:
                putchar(' ');
                pc++;
                break;
            case TAC_PRINT_NL:
                putchar('\n');
                pc++;
                break;
            default:
                pc++;
                break;
        }
        if (err) break;
    }

    if (!quiet_output) {
        printf("========================================================================================\n");
    }

    free(temps);
    free(vars);
    free(lbl_pc);
    return err;
}
