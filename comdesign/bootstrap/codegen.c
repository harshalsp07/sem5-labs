/*=============================================================================
 * MiniC+ Target Code Emitters:
 *   1) Native C99 Target Emitter (full language: int, double, bool, print, control flow)
 *   2) Intel 8085 Machine Code Emitter (backward-compatible 8-bit int subset)
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

/* ---------------- C99 Native Code Generator ---------------- */
static void emit_c_indent(FILE *f, int depth) {
    for (int i = 0; i < depth; i++) fprintf(f, "    ");
}

static void emit_c_escaped(FILE *f, const char *s) {
    fputc('"', f);
    for (const unsigned char *p = (const unsigned char *)s; p && *p; p++) {
        switch (*p) {
            case '\n': fprintf(f, "\\n"); break;
            case '\t': fprintf(f, "\\t"); break;
            case '\r': fprintf(f, "\\r"); break;
            case '\\': fprintf(f, "\\\\"); break;
            case '"':  fprintf(f, "\\\""); break;
            default:   fputc(*p, f); break;
        }
    }
    fputc('"', f);
}

static void emit_c_expr(FILE *f, const Node *n) {
    if (!n) return;
    switch (n->kind) {
        case N_INT_LIT:  fprintf(f, "%lldLL", n->ival); break;
        case N_DBL_LIT:  fprintf(f, "%.17g", (n->dval == 0.0) ? 0.0 : n->dval); break;
        case N_BOOL_LIT: fprintf(f, "%s", n->ival ? "true" : "false"); break;
        case N_VAR:      fprintf(f, "v%d_%s", n->sym_id, n->name); break;
        case N_CAST:
            if (n->val_type == TY_DOUBLE) fprintf(f, "((double)(");
            else if (n->val_type == TY_BOOL) fprintf(f, "((");
            else fprintf(f, "((long long)(");
            emit_c_expr(f, n->l);
            if (n->val_type == TY_BOOL) fprintf(f, ") != 0)");
            else fprintf(f, "))");
            break;
        case N_UNARY:
            fprintf(f, "(%s", n->op == OP_NEG ? "-" : (n->op == OP_NOT ? "!" : "+"));
            emit_c_expr(f, n->l);
            fprintf(f, ")");
            break;
        case N_BIN:
            fprintf(f, "(");
            emit_c_expr(f, n->l);
            fprintf(f, " %s ", op_name(n->op));
            emit_c_expr(f, n->r);
            fprintf(f, ")");
            break;
        default:
            break;
    }
}

static void emit_c_stmt(FILE *f, const Node *n, int depth) {
    if (!n) return;
    switch (n->kind) {
        case N_BLOCK:
            emit_c_indent(f, depth);
            fprintf(f, "{\n");
            for (const Node *c = n->body; c; c = c->next) emit_c_stmt(f, c, depth + 1);
            emit_c_indent(f, depth);
            fprintf(f, "}\n");
            break;

        case N_DECL: {
            emit_c_indent(f, depth);
            const char *ctype = (n->decl_type == TY_DOUBLE) ? "double"
                              : (n->decl_type == TY_BOOL ? "bool" : "long long");
            fprintf(f, "%s v%d_%s = ", ctype, n->sym_id, n->name);
            if (n->init) emit_c_expr(f, n->init);
            else fprintf(f, "%s", n->decl_type == TY_DOUBLE ? "0.0" : (n->decl_type == TY_BOOL ? "false" : "0LL"));
            fprintf(f, "; (void)v%d_%s;\n", n->sym_id, n->name);
            break;
        }

        case N_ASSIGN:
            emit_c_indent(f, depth);
            fprintf(f, "v%d_%s = ", n->sym_id, n->name);
            emit_c_expr(f, n->l);
            fprintf(f, ";\n");
            break;

        case N_PRINT: {
            int first = 1;
            for (const Node *a = n->args; a; a = a->next) {
                if (!first) {
                    emit_c_indent(f, depth);
                    fprintf(f, "putchar(' ');\n");
                }
                first = 0;
                emit_c_indent(f, depth);
                if (a->kind == N_STR_LIT) {
                    fprintf(f, "fputs(");
                    emit_c_escaped(f, a->str_val ? a->str_val : "");
                    fprintf(f, ", stdout);\n");
                } else if (a->val_type == TY_DOUBLE) {
                    fprintf(f, "minic_print_dbl(");
                    emit_c_expr(f, a);
                    fprintf(f, ");\n");
                } else if (a->val_type == TY_BOOL) {
                    fprintf(f, "fputs((");
                    emit_c_expr(f, a);
                    fprintf(f, ") ? \"true\" : \"false\", stdout);\n");
                } else {
                    fprintf(f, "printf(\"%%lld\", (long long)(");
                    emit_c_expr(f, a);
                    fprintf(f, "));\n");
                }
            }
            emit_c_indent(f, depth);
            fprintf(f, "putchar('\\n');\n");
            break;
        }

        case N_IF:
            emit_c_indent(f, depth);
            fprintf(f, "if (");
            emit_c_expr(f, n->cond);
            fprintf(f, ") {\n");
            if (n->then_b->kind == N_BLOCK) {
                for (const Node *c = n->then_b->body; c; c = c->next) emit_c_stmt(f, c, depth + 1);
            } else {
                emit_c_stmt(f, n->then_b, depth + 1);
            }
            emit_c_indent(f, depth);
            fprintf(f, "}");
            if (n->else_b) {
                fprintf(f, " else {\n");
                if (n->else_b->kind == N_BLOCK) {
                    for (const Node *c = n->else_b->body; c; c = c->next) emit_c_stmt(f, c, depth + 1);
                } else {
                    emit_c_stmt(f, n->else_b, depth + 1);
                }
                emit_c_indent(f, depth);
                fprintf(f, "}\n");
            } else {
                fprintf(f, "\n");
            }
            break;

        case N_WHILE:
            emit_c_indent(f, depth);
            fprintf(f, "while (");
            emit_c_expr(f, n->cond);
            fprintf(f, ") {\n");
            if (n->body->kind == N_BLOCK) {
                for (const Node *c = n->body->body; c; c = c->next) emit_c_stmt(f, c, depth + 1);
            } else {
                emit_c_stmt(f, n->body, depth + 1);
            }
            emit_c_indent(f, depth);
            fprintf(f, "}\n");
            break;

        default:
            break;
    }
}

int emit_c_program(const Node *root, const char *out_path) {
    FILE *f = fopen(out_path, "w");
    if (!f) {
        perror("[Codegen-C] Failed to open output path");
        return 1;
    }
    fprintf(f, "/* Generated by MiniC+ Bootstrap Compiler */\n");
    fprintf(f, "#include <stdio.h>\n");
    fprintf(f, "#include <stdbool.h>\n\n");
    fprintf(f, "static inline void minic_print_dbl(double v) {\n");
    fprintf(f, "    if (v == 0.0) v = 0.0;\n");
    fprintf(f, "    printf(\"%%.10g\", v);\n");
    fprintf(f, "}\n\n");
    fprintf(f, "int main(void) {\n");
    if (root) {
        for (const Node *c = root->body; c; c = c->next) {
            emit_c_stmt(f, c, 1);
        }
    }
    fprintf(f, "    return 0;\n");
    fprintf(f, "}\n");
    fclose(f);
    return 0;
}

/* ---------------- Intel 8085 Machine Code Emitter ---------------- */
typedef struct {
    unsigned char bytes[2048];
    int           len;
    unsigned int  base;
    int           supported;
    char          reason[160];
} Buf8085;

static const unsigned char PREAMBLE_8085[34] = {
    0xC3, 0x22, 0x28,
    0x4F, 0x78, 0xB7, 0xCA, 0x12, 0x28, 0x57, 0x3E, 0x00, 0x81, 0x15, 0xC2, 0x0C, 0x28, 0xC9, 0x3E, 0x00, 0xC9,
    0x0E, 0x00, 0xB8, 0xDA, 0x20, 0x28, 0x90, 0x0C, 0xC3, 0x17, 0x28, 0x79, 0xC9
};

static void b85_emit(Buf8085 *b, unsigned char v) {
    if (b->len < (int)sizeof(b->bytes)) b->bytes[b->len++] = v;
}

static void b85_emit16(Buf8085 *b, unsigned int addr) {
    b85_emit(b, (unsigned char)(addr & 0xFF));
    b85_emit(b, (unsigned char)((addr >> 8) & 0xFF));
}

static void b85_expr(Buf8085 *b, const Node *n) {
    if (!b->supported || !n) return;
    switch (n->kind) {
        case N_INT_LIT:
            if (n->ival < 0 || n->ival > 255) {
                b->supported = 0;
                snprintf(b->reason, sizeof(b->reason), "integer literal %lld outside 8-bit 0..255", n->ival);
                return;
            }
            b85_emit(b, 0x3E); /* MVI A, val */
            b85_emit(b, (unsigned char)n->ival);
            break;
        case N_VAR:
            b85_emit(b, 0x3A); /* LDA addr */
            b85_emit16(b, (unsigned int)n->var_addr);
            break;
        case N_BIN:
            if (n->op != OP_ADD && n->op != OP_SUB && n->op != OP_MUL && n->op != OP_DIV) {
                b->supported = 0;
                snprintf(b->reason, sizeof(b->reason), "operator '%s' requires TAC VM / C target", op_name(n->op));
                return;
            }
            b85_expr(b, n->l);
            b85_emit(b, 0xF5); /* PUSH PSW */
            b85_expr(b, n->r);
            b85_emit(b, 0x47); /* MOV B, A */
            b85_emit(b, 0xF1); /* POP PSW */
            if (n->op == OP_ADD) b85_emit(b, 0x80);
            else if (n->op == OP_SUB) b85_emit(b, 0x90);
            else if (n->op == OP_MUL) { b85_emit(b, 0xCD); b85_emit16(b, 0x2803); }
            else if (n->op == OP_DIV) { b85_emit(b, 0xCD); b85_emit16(b, 0x2815); }
            break;
        default:
            b->supported = 0;
            snprintf(b->reason, sizeof(b->reason), "expression node exceeds 8085 8-bit integer subset");
            break;
    }
}

static void b85_stmt(Buf8085 *b, const Node *n) {
    if (!b->supported || !n) return;
    switch (n->kind) {
        case N_DECL:
            if (n->decl_type != TY_INT) {
                b->supported = 0;
                snprintf(b->reason, sizeof(b->reason), "type '%s' requires TAC VM / C target (8085 supports 8-bit int)", type_name(n->decl_type));
                return;
            }
            if (n->init) {
                b85_expr(b, n->init);
                if (!b->supported) return;
                b85_emit(b, 0x32); /* STA addr */
                b85_emit16(b, (unsigned int)n->var_addr);
            }
            break;
        case N_ASSIGN:
            if (n->val_type != TY_INT) {
                b->supported = 0;
                snprintf(b->reason, sizeof(b->reason), "non-int assignment requires TAC VM / C target");
                return;
            }
            b85_expr(b, n->l);
            if (!b->supported) return;
            b85_emit(b, 0x32);
            b85_emit16(b, (unsigned int)n->var_addr);
            break;
        default:
            b->supported = 0;
            snprintf(b->reason, sizeof(b->reason), "control-flow / print requires TAC VM / C target");
            break;
    }
}

int emit_8085_program(const Node *root, int quiet) {
    Buf8085 b;
    memset(&b, 0, sizeof(b));
    b.base      = MEM_BASE_8085;
    b.supported = 1;
    for (int i = 0; i < 34; i++) b85_emit(&b, PREAMBLE_8085[i]);

    if (root) {
        for (const Node *c = root->body; c; c = c->next) {
            b85_stmt(&b, c);
            if (!b.supported) break;
        }
    }
    b85_emit(&b, 0x76); /* HLT */

    if (quiet) return b.supported ? 0 : 1;

    printf("\n========================================================================================\n");
    printf("                    INTEL 8085 MACHINE CODE COMPATIBILITY (2800H+)\n");
    printf("========================================================================================\n");
    if (!b.supported) {
        printf("  Status: Extended MiniC+ target active (%s).\n", b.reason);
        printf("  Note  : Executed via TAC VM and lowered to native C99.\n");
        printf("========================================================================================\n");
        return 1;
    }
    printf("  Status: Eligible for direct Intel 8085 code generation (%d bytes @ 2800H..%04XH)\n",
           b.len, b.base + (unsigned int)b.len - 1);
    for (int i = 0; i < b.len; i += 16) {
        printf("  %04X: ", b.base + (unsigned int)i);
        for (int j = 0; j < 16 && i + j < b.len; j++) {
            printf("%02X ", b.bytes[i + j]);
        }
        printf("\n");
    }
    printf("========================================================================================\n");
    return 0;
}
