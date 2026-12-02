%{
/*=================================================================
 * MiniC Syntax Parser  (Flex + Bison Implementation)
 * Target: Compiler Design Laboratory
 *
 * Grammar phase of the parser package. Verifies MiniC programs
 * against the extended context-free grammar, builds an abstract
 * syntax tree, maintains a symbol table with 8085-style variable
 * addresses, and reports syntax errors with statement-level
 * recovery (resynchronization at the next ';').
 *
 * Extended grammar (vs. the reference grammar in Lexer/REPORT.md):
 *   expr    -> simple ( '>' | '==' ) simple ?    NEW: comparison
 *   factor  -> IDENT | NUMBER | '(' expr ')'     NEW: grouping
 *=================================================================*/

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern int  yylex(void);
extern int  yylineno;
extern int  token_count;
extern int  invalid_chars;
extern FILE *yyin;
extern void yy_scan_string(const char *str);

/* Symbol table entry (definition here; full use in the epilogue). */
typedef struct {
    char  name[48];         /* variable name                   */
    int   line;             /* declaration line                */
    int   addr;             /* simulated address, 3800H + i    */
    int   has_init;         /* 0 none / 1 constant / 2 expr    */
    long  init_val;
    struct Node *init;      /* pointer only: Node may still be incomplete */
} Symbol;

/* Forward declarations: bodies live in the epilogue below. */
static void print_sections(void);
static void add_stmt(struct Node *n);
static void add_symbol_raw(const char *name, int line, struct Node *init);
static Symbol *lookup(const char *name);
static void log_stmt(const char *kind, int line, const char *name,
                     const struct Node *rhs);
static struct Node *makenode(int kind, int line);
static void free_node(struct Node *n);
static void tree_print(const struct Node *n, const char *prefix, int last);
static void expr_to_str(const struct Node *n, char *out, int cap);
void   yyerror(const char *msg);
%}

%code requires {
  /* Token values that must be visible to the scanner (parser.l). */
  struct TokInfo {
    char *text;   /* scanned identifier text          */
    int   ival;   /* numeric literal value (0..255)   */
    int   line;   /* source line of the token         */
  };
  /* Abstract Syntax Tree node kinds. */
  typedef enum { N_DECL, N_ASSIGN, N_VAR, N_NUM, N_BIN } NodeKind;
  /* Abstract Syntax Tree node. */
  struct Node {
    int          kind;      /* N_DECL/N_ASSIGN/N_VAR/N_NUM/N_BIN */
    int          line;      /* source line where node starts     */
    char         name[48];  /* identifier (DECL/ASSIGN/VAR)      */
    long         value;     /* numeric literal (NUM)             */
    int          op;        /* token code of operator (BIN)      */
    int          var_addr;  /* simulated address, 3800H + i      */
    struct Node *l, *r;     /* operands (BIN) / rhs (ASSIGN)     */
    struct Node *init;      /* initializer expression (DECL)     */
  };
}

%code provides {
  /* Called from parser.l when a literal number / identifier is scanned. */
  struct TokInfo *mk_num(int value, int line);
  struct TokInfo *mk_ident(char *text, int line);
}

%union {
  struct Node   *node;
  struct TokInfo *tinfo;
}

/* --- Token aliases: bison's 'unexpected/expecting' lists then read
 *     exactly like the language itself ------------------------------ */
%token <tinfo> TOK_NUM         "number"
%token <tinfo> TOK_IDENT       "identifier"
%token        TOK_INT         "int"
%token        TOK_PLUS        "'+'"
%token        TOK_MINUS       "'-'"
%token        TOK_STAR        "'*'"
%token        TOK_SLASH       "'/'"
%token        TOK_EQUAL       "'='"
%token        TOK_GT          "'>'"
%token        TOK_EQEQ        "'=='"
%token        TOK_LPAREN      "'('"
%token        TOK_RPAREN      "')'"
%token        TOK_SEMI        "';'"

%type <node> decl_tail decl assign expr simple term factor

%define parse.error detailed

%%

/* ------------------------------------------------------------------
 * MiniC extended grammar
 *   program      -> stmt_list
 *   stmt_list    -> item*
 *   decl         -> 'int' IDENT ('=' expr)? ';'
 *   assign       -> IDENT '=' expr ';'
 *   expr         -> simple ( '>' | '==' ) simple ?
 *   simple       -> term ( ('+' | '-') term )*
 *   term         -> factor ( ('*' | '/') factor )*
 *   factor       -> IDENT | NUMBER | '(' expr ')'
 * Precedence is carried by the grammar levels themselves, exactly
 * like the recursive-descent subroutines in parser.asm.
 * ------------------------------------------------------------------ */

program
    : stmt_list   { print_sections(); }   /* full parse: show results */
    | %empty      { print_sections(); }   /* empty source is legal    */
    ;

stmt_list
    : stmt_list item
    | item
    ;

item
    : decl
    | assign
    | error TOK_SEMI     /* resynchronize at the next ';' */
        { printf("  SYNC line %-2d  statement skipped after error; parser resumed\n", yylineno); }
    ;

decl
    : TOK_INT TOK_IDENT decl_tail TOK_SEMI
        {
            $$ = makenode(N_DECL, $2->line);
            strncpy($$->name, $2->text, 47);
            $$->init = $3;
            add_symbol_raw($2->text, $2->line, $3);
            add_stmt($$);
            log_stmt("decl", $2->line, $2->text, $3);
        }
    ;

decl_tail
    : %empty           { $$ = NULL; }
    | TOK_EQUAL expr   { $$ = $2; }
    ;

assign
    : TOK_IDENT TOK_EQUAL expr TOK_SEMI
        {
            Symbol *s = lookup($1->text);
            $$ = makenode(N_ASSIGN, $1->line);
            strncpy($$->name, $1->text, 47);
            $$->var_addr = s ? s->addr : 0;
            $$->l = $3;
            add_stmt($$);
            log_stmt("assign", $1->line, $1->text, $3);
        }
    ;

expr
    : simple            { $$ = $1; }
    | simple TOK_GT     simple
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_GT;   $$->l = $1; $$->r = $3; }
    | simple TOK_EQEQ   simple
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_EQEQ; $$->l = $1; $$->r = $3; }
    ;

simple
    : term              { $$ = $1; }
    | simple TOK_PLUS   term
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_PLUS;  $$->l = $1; $$->r = $3; }
    | simple TOK_MINUS  term
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_MINUS; $$->l = $1; $$->r = $3; }
    ;

term
    : factor            { $$ = $1; }
    | term TOK_STAR     factor
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_STAR;  $$->l = $1; $$->r = $3; }
    | term TOK_SLASH    factor
        { $$ = makenode(N_BIN, $1->line); $$->op = TOK_SLASH; $$->l = $1; $$->r = $3; }
    ;

factor
    : TOK_IDENT
        {
            Symbol *s = lookup($1->text);
            $$ = makenode(N_VAR, $1->line);
            strncpy($$->name, $1->text, 47);
            $$->var_addr = s ? s->addr : 0;
        }
    | TOK_NUM
        { $$ = makenode(N_NUM, $1->line); $$->value = $1->ival; }
    | TOK_LPAREN expr TOK_RPAREN
        { $$ = $2; }   /* grouping: the parenthesis structure is
                          already encoded by the tree shape */
    ;

%%

/* ==================================================================
 * Epilogue: everything the grammar actions and main() rely on.
 * ================================================================== */

#define MAX_STMS 4096
#define MAX_SYMS 256

static struct Node *stmts[MAX_STMS];   /* statement list in order */
static int          stmt_count  = 0;
static Symbol       symtab[MAX_SYMS];
static int          sym_count   = 0;
static int          error_count = 0;

/* --- Node & token helpers ---------------------------------------- */
struct TokInfo *mk_num(int value, int line) {
    static struct TokInfo t;
    t.ival = value;
    t.line = line;
    t.text = "";
    return &t;
}

struct TokInfo *mk_ident(char *text, int line) {
    struct TokInfo *t = (struct TokInfo *)malloc(sizeof(struct TokInfo));
    if (!t) { fprintf(stderr, "[Parser] out of memory\n"); exit(1); }
    t->text = text ? text : "";
    t->ival = 0;
    t->line = line;
    return t;
}

static struct Node *makenode(int kind, int line) {
    struct Node *n = (struct Node *)calloc(1, sizeof(struct Node));
    if (!n) { fprintf(stderr, "[Parser] out of memory\n"); exit(1); }
    n->kind = kind;
    n->line = line;
    return n;
}

static void add_stmt(struct Node *n) {
    if (stmt_count < MAX_STMS) stmts[stmt_count++] = n;
}

static void add_symbol_raw(const char *name, int line, struct Node *init) {
    if (sym_count >= MAX_SYMS) return;
    Symbol *s = &symtab[sym_count++];
    strncpy(s->name, name, 47);
    s->name[47] = '\0';
    s->line = line;
    s->addr = 0x3800 + (sym_count - 1);   /* 1 byte per variable */
    s->init = init;
    if (init == NULL)               s->has_init = 0;
    else if (init->kind == N_NUM) { s->has_init = 1; s->init_val = init->value; }
    else                            s->has_init = 2;
}

static Symbol *lookup(const char *name) {
    for (int i = 0; i < sym_count; i++)
        if (strcmp(symtab[i].name, name) == 0) return &symtab[i];
    return NULL;
}

/* --- Report helpers ----------------------------------------------
 * Renders an expression back to inline text. Sub-expressions are
 * always parenthesized so the string stays unambiguous regardless
 * of the tree shape it came from.                                   */
static const char *opsym(int op) {
    switch (op) {
        case TOK_PLUS:  return "+";
        case TOK_MINUS: return "-";
        case TOK_STAR:  return "*";
        case TOK_SLASH: return "/";
        case TOK_GT:    return ">";
        case TOK_EQEQ:  return "==";
    }
    return "?";
}

static void expr_to_str(const struct Node *n, char *out, int cap) {
    if (!n) { snprintf(out, cap, "<none>"); return; }
    char lhs[128], rhs[128];
    switch (n->kind) {
        case N_NUM: snprintf(out, cap, "%ld", n->value); break;
        case N_VAR: snprintf(out, cap, "%s",   n->name); break;
        case N_BIN:
            expr_to_str(n->l, lhs, sizeof(lhs));
            expr_to_str(n->r, rhs, sizeof(rhs));
            snprintf(out, cap, "(%.100s %s %.100s)", lhs, opsym(n->op), rhs);
            break;
        default: snprintf(out, cap, "<expr>"); break;
    }
}

/* Maximum expression nesting depth of one subtree. */
static int expr_depth(const struct Node *n) {
    if (!n) return 0;
    int dl = expr_depth(n->l), dr = expr_depth(n->r), di = expr_depth(n->init);
    int kids = dl > dr ? dl : dr;
    if (di > kids) kids = di;
    return (n->kind == N_BIN) ? kids + 1 : kids;
}

#define TOK_GT_CODE    TOK_GT
#define TOK_EQEQ_CODE  TOK_EQEQ

static void cmp_scan(const struct Node *n, int *gt, int *eq) {
    if (!n) return;
    if (n->kind == N_BIN && n->op == TOK_GT_CODE)   (*gt)++;
    if (n->kind == N_BIN && n->op == TOK_EQEQ_CODE) (*eq)++;
    cmp_scan(n->l, gt, eq);
    cmp_scan(n->r, gt, eq);
    cmp_scan(n->init, gt, eq);
}

/* --- ASCII tree printer (terminal and report friendly) ----------- */
static void tree_print(const struct Node *n, const char *prefix, int last) {
    char sub[160];
    snprintf(sub, sizeof(sub), "%s%s", prefix, last ? "    " : "|   ");
    switch (n->kind) {
        case N_DECL: {
            Symbol *s = lookup(n->name);
            printf("%s%s-- DECL '%s' @ %04XH  (line %d, %s)\n",
                   prefix, last ? "`" : "|", n->name,
                   s ? s->addr : 0x3800, n->line,
                   n->init ? "initialized" : "no initializer");
            if (n->init) tree_print(n->init, sub, 1);
            break;
        }
        case N_ASSIGN: {
            Symbol *s = lookup(n->name);
            printf("%s%s-- ASSIGN '%s' @ %04XH  (line %d)\n",
                   prefix, last ? "`" : "|", n->name,
                   s ? s->addr : 0x3800, n->line);
            if (n->l) tree_print(n->l, sub, 1);
            break;
        }
        case N_BIN:
            printf("%s%s-- %s\n", prefix, last ? "`" : "|", opsym(n->op));
            tree_print(n->l, sub, 0);
            tree_print(n->r, sub, 1);
            break;
        case N_VAR:
            printf("%s%s-- VAR '%s'\n", prefix, last ? "`" : "|", n->name);
            break;
        case N_NUM:
            printf("%s%s-- NUM %ld\n", prefix, last ? "`" : "|", n->value);
            break;
    }
}

/* --- Parsing progress log (one line per recognized statement) ---- */
static void log_stmt(const char *kind, int line, const char *name,
                     const struct Node *rhs) {
    char txt[256] = "";
    if (rhs) expr_to_str(rhs, txt, sizeof(txt));
    printf("  OK   line %-2d  %-6s  %-10s%s%s\n", line, kind, name,
           txt[0] ? "= " : "", txt);
}

/* --- Final sections printed when the whole program reduces ------- */
static void print_sections(void) {
    printf("\n========================================================================================\n");
    printf("           MINIC PARSE TREE (Abstract Syntax) - Parser Phase Output\n");
    printf("========================================================================================\n");
    if (stmt_count == 0)
        printf(" (empty program: no statements to display)\n");
    else {
        printf("PROG\n");
        for (int i = 0; i < stmt_count; i++)
            tree_print(stmts[i], "", i == stmt_count - 1);
    }

    printf("\n========================================================================================\n");
    printf("         MINIC SYMBOL TABLE (Parser Phase View, 8085 Address Layout)\n");
    printf("========================================================================================\n");
    printf(" %-5s | %-4s | %-10s | %-4s | %-11s | %s\n",
           "Index", "Line", "Name", "Kind", "Memory Addr", "Initializer");
    printf("----------------------------------------------------------------------------------------\n");
    if (sym_count == 0)
        printf(" (no declarations)\n");
    else
        for (int i = 0; i < sym_count; i++) {
            char init[192] = "none";
            if (symtab[i].has_init == 1)
                snprintf(init, sizeof(init), "constant %ld", symtab[i].init_val);
            else if (symtab[i].has_init == 2) {
                char e[160];
                expr_to_str(symtab[i].init, e, sizeof(e));
                snprintf(init, sizeof(init), "expr: %s", e);
            }
            printf(" %-5d | %-4d | %-10s | %-4s |    %04XH     | %s\n",
                   i, symtab[i].line, symtab[i].name, "int", symtab[i].addr, init);
        }
    printf("----------------------------------------------------------------------------------------\n");

    int dmax = 0, gt_total = 0, eq_total = 0;
    for (int i = 0; i < stmt_count; i++) {
        int d = expr_depth(stmts[i]);
        if (d > dmax) dmax = d;
        cmp_scan(stmts[i], &gt_total, &eq_total);
    }

    printf("\n========================================================================================\n");
    printf("                                     SYNTAX SUMMARY\n");
    printf("========================================================================================\n");
    printf("  Statements recognized : %d\n", stmt_count);
    printf("  Variables declared    : %d\n", sym_count);
    printf("  Tokens consumed       : %d (including the EOF sentinel)\n", token_count);
    printf("  Comparison operators  : %d   ('>' : %d, '==' : %d)\n",
           gt_total + eq_total, gt_total, eq_total);
    printf("  Max expression depth  : %d\n", dmax);
    printf("  Invalid characters    : %d\n", invalid_chars);
    printf("  Syntax errors         : %d\n", error_count);
    printf("========================================================================================\n");
}

/* Free the full tree bottom-up (children first, then the node). */
static void free_node(struct Node *n) {
    if (!n) return;
    switch (n->kind) {
        case N_DECL:   free_node(n->init); free_node(n->l); break;
        case N_ASSIGN: free_node(n->l);    break;
        case N_BIN:    free_node(n->l); free_node(n->r); break;
        default: break;
    }
    free(n);
}

/* ------------------------------------------------------------------ */
/* Driver: mirrors the banner/echo style of Lexer/lexer.l             */
/* ------------------------------------------------------------------ */
void yyerror(const char *msg) {
    error_count++;
    printf("  ERR  line %-2d  syntax error: %s\n", yylineno, msg);
}

int main(int argc, char **argv) {
    printf("******************************************************************\n");
    printf("*            MiniC Syntax Parser (Flex + Bison + 8085)           *\n");
    printf("******************************************************************\n");

    FILE *in = NULL;
    if (argc > 1) {
        in = fopen(argv[1], "r");
        if (!in) {
            perror("Error opening input file");
            return 2;
        }
        printf("Reading MiniC source code from file: %s\n", argv[1]);
    } else {
        printf("No input file provided. Using default MiniC reference test program...\n\n");
    }

    /* Echo the source program (same section style as the lexer). */
    printf("--- Source Program ---\n");
    if (in) {
        int c;
        while ((c = fgetc(in)) != EOF) putchar(c);
        printf("\n----------------------\n");
        rewind(in);
        yyin = in;
    } else {
        const char *default_code =
            "// Reference MiniC Program\n"
            "int a;\n"
            "int b = 5;\n"
            "int c = a * b + 3;\n"
            "int d;\n"
            "d = c - b * 2;\n";
        printf("%s----------------------\n", default_code);
        yy_scan_string(default_code);
    }

    printf("\nParsing...\n\n");
    yyparse();

    printf("\n========================================================================================\n");
    if (error_count > 0)
        printf(" Result: SYNTAX REJECTED (%d error%s) - program violates the MiniC grammar.\n",
               error_count, error_count == 1 ? "" : "s");
    else
        printf(" Result: SYNTAX ACCEPTED - program satisfies the extended MiniC grammar.\n");
    printf("========================================================================================\n");

    if (in) fclose(in);
    for (int i = 0; i < stmt_count; i++) free_node(stmts[i]);
    return error_count > 0 ? 1 : 0;
}
