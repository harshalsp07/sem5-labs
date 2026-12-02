/*=============================================================================
 * MiniC+ Bootstrap Compiler — Driver & Diagnostic Reports
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

extern FILE *yyin;
extern int   yyparse(void);
extern void  yy_scan_string(const char *str);
extern int   yylineno;

static void print_token_report(void) {
    printf("\n========================================================================================\n");
    printf("                         MINIC+ TOKEN STREAM (8085-Compatible 2800H+)\n");
    printf("========================================================================================\n");
    printf(" %-5s | %-7s | %-10s | %-12s | %-16s | %-14s\n",
           "Index", "Line:Col", "Code (Hex)", "Token Name", "Lexeme", "8085 Addr/Val");
    printf("----------------------------------------------------------------------------------------\n");
    for (int i = 0; i < g_token_count; i++) {
        const TokenRecord *t = &g_tokens[i];
        printf(" #%-4d | %3d:%-3d | 0x%02X (%2d)  | %-12s | %-16.16s | %04XH (0x%02X)\n",
               i, t->line, t->col, t->token_id, t->token_id,
               t->token_name, t->lexeme, t->mem_addr, t->val_byte);
    }
    printf("========================================================================================\n");
    printf(" Total Tokens: %d (excluding EOF)\n", g_token_count > 0 ? g_token_count - 1 : 0);
}

static void print_usage(const char *prog) {
    printf("Usage: %s [options] [file.mc]\n", prog);
    printf("Options:\n");
    printf("  --all          Print tokens, AST, symbol table, TAC IR, runtime output, 8085 check\n");
    printf("  --tokens       Include full 2800H token table\n");
    printf("  --ast          Include typed AST\n");
    printf("  --ir           Include Three-Address Code IR\n");
    printf("  --dump-8085    Include Intel 8085 machine code output (when integer-subset)\n");
    printf("  --emit-c FILE  Write equivalent standalone C99 source to FILE\n");
    printf("  --no-opt       Disable constant-folding optimization\n");
    printf("  --run-only     Print only program runtime output (for differential verification)\n");
    printf("  --trace-vm     Print VM step trace to stderr\n");
    printf("  -h, --help     Show this help\n");
}

int main(int argc, char **argv) {
    const char *input_path = NULL;
    const char *emit_c_path = NULL;
    int show_tokens = 0;
    int show_ast    = 0;
    int show_ir     = 0;
    int show_8085   = 0;
    int enable_opt  = 1;
    int run_only    = 0;
    int trace_vm    = 0;
    int explicit_section = 0;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--all") == 0) {
            show_tokens = show_ast = show_ir = show_8085 = explicit_section = 1;
        } else if (strcmp(argv[i], "--tokens") == 0) {
            show_tokens = explicit_section = 1;
        } else if (strcmp(argv[i], "--ast") == 0) {
            show_ast = explicit_section = 1;
        } else if (strcmp(argv[i], "--ir") == 0) {
            show_ir = explicit_section = 1;
        } else if (strcmp(argv[i], "--dump-8085") == 0) {
            show_8085 = explicit_section = 1;
        } else if (strcmp(argv[i], "--no-opt") == 0) {
            enable_opt = 0;
        } else if (strcmp(argv[i], "--run-only") == 0) {
            run_only = 1;
        } else if (strcmp(argv[i], "--trace-vm") == 0) {
            trace_vm = 1;
        } else if (strcmp(argv[i], "--emit-c") == 0 && i + 1 < argc) {
            emit_c_path = argv[++i];
        } else if (strcmp(argv[i], "-h") == 0 || strcmp(argv[i], "--help") == 0) {
            print_usage(argv[0]);
            return 0;
        } else if (argv[i][0] == '-') {
            fprintf(stderr, "Unknown option: %s\n", argv[i]);
            print_usage(argv[0]);
            return 2;
        } else {
            input_path = argv[i];
        }
    }

    if (!explicit_section && !run_only) {
        show_ast = 1;
        show_ir  = 1;
    }

    reset_lexer_state();
    yylineno = 1;

    FILE *in = NULL;
    if (!run_only) {
        printf("****************************************************************************************\n");
        printf("*            MiniC+ Bootstrap Compiler (Flex + Bison + Sema + TAC VM + C99)            *\n");
        printf("****************************************************************************************\n");
    }

    if (input_path) {
        in = fopen(input_path, "r");
        if (!in) {
            perror("Error opening input file");
            return 2;
        }
        if (!run_only) {
            printf("Input file: %s (opt=%s)\n\n--- Source Program ---\n",
                   input_path, enable_opt ? "on" : "off");
            int ch;
            while ((ch = fgetc(in)) != EOF) putchar(ch);
            printf("\n----------------------\n");
            rewind(in);
        }
        yyin = in;
    } else {
        const char *demo_src =
            "// Built-in MiniC+ Bootstrap Demo (double + int promotion + control flow + print)\n"
            "int n = 5;\n"
            "double pi = 3.14159;\n"
            "double radius = 2.5;\n"
            "double area = pi * radius * radius;\n"
            "print(\"area =\", area);\n"
            "int i = 1;\n"
            "int fact = 1;\n"
            "while (i <= n) {\n"
            "    fact = fact * i;\n"
            "    i = i + 1;\n"
            "}\n"
            "if (fact > 100) {\n"
            "    print(\"factorial\", n, \"=\", fact, \"(large)\");\n"
            "} else {\n"
            "    print(\"factorial\", n, \"=\", fact, \"(small)\");\n"
            "}\n";
        if (!run_only) {
            printf("No input file provided; compiling built-in MiniC+ demo (opt=%s)\n\n--- Source Program ---\n%s----------------------\n",
                   enable_opt ? "on" : "off", demo_src);
        }
        yy_scan_string(demo_src);
    }

    int parse_rc = yyparse();
    if (in) fclose(in);

    if (show_tokens && !run_only) {
        print_token_report();
    }

    if (parse_rc != 0 || g_syntax_errors > 0 || g_invalid_chars > 0) {
        if (!run_only) {
            printf("\nResult: COMPILATION FAILED (%d lexical error(s), %d syntax error(s)).\n",
                   g_invalid_chars, g_syntax_errors);
        }
        free_ast(g_program_root);
        return 1;
    }

    int sema_err = analyze_program(g_program_root, enable_opt);
    if (show_ast && !run_only) {
        print_ast(g_program_root);
    }

    if (sema_err > 0) {
        if (!run_only) {
            print_symbol_table();
            printf("\nResult: SEMANTIC CHECK FAILED (%d error(s), %d warning(s)).\n",
                   sema_err, g_sema_warnings);
        }
        free_ast(g_program_root);
        return 1;
    }

    TacProgram tac;
    generate_tac(g_program_root, &tac);
    if (show_ir && !run_only) {
        print_tac(&tac);
    }

    if (emit_c_path) {
        if (emit_c_program(g_program_root, emit_c_path) != 0) {
            free_ast(g_program_root);
            return 1;
        }
        if (!run_only) {
            printf("Emitted C99 target: %s\n", emit_c_path);
        }
    }

    int vm_rc = execute_tac_vm(&tac, trace_vm, run_only);

    if (!run_only) {
        print_symbol_table();
        if (show_8085) {
            emit_8085_program(g_program_root, 0);
        }
        printf("\n========================================================================================\n");
        printf("  Summary: tokens=%d | symbols=%d | folds=%d | tac_ops=%d | warnings=%d | exit=%d\n",
               g_token_count > 0 ? g_token_count - 1 : 0,
               g_sym_count, g_folds_applied, tac.count, g_sema_warnings, vm_rc);
        printf("========================================================================================\n");
    }

    free_ast(g_program_root);
    return vm_rc;
}
