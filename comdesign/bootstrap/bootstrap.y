%{
/*=============================================================================
 * MiniC+ Bootstrap Syntax Parser (Bison LALR(1))
 * Extends parser/parser.y with:
 *   - double type + floating-point literals
 *   - bool type + true / false literals
 *   - print(...) statements with expressions and string labels
 *   - if / else conditionals and while loops + { ... } block scopes
 *   - full relational (<, <=, >, >=, ==, !=), logical (&&, ||, !),
 *     modulo (%), and unary (+/-) operators
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

extern int yylex(void);
extern int yylineno;
void yyerror(const char *msg);

Node *g_program_root  = NULL;
int   g_syntax_errors = 0;

/* Track TokInfo allocations so everything frees cleanly */
static TokInfo *g_tok_allocs[16384];
static int      g_tok_alloc_cnt = 0;

static TokInfo *alloc_tok(int line, int col) {
    TokInfo *t = (TokInfo *)calloc(1, sizeof(TokInfo));
    if (!t) { fprintf(stderr, "[Parser] Out of memory\n"); exit(1); }
    t->line = line;
    t->col  = col;
    if (g_tok_alloc_cnt < 16384) g_tok_allocs[g_tok_alloc_cnt++] = t;
    return t;
}

TokInfo *mk_int_tok(long long v, int line, int col) {
    TokInfo *t = alloc_tok(line, col);
    t->ival = v;
    return t;
}

TokInfo *mk_dbl_tok(double v, int line, int col) {
    TokInfo *t = alloc_tok(line, col);
    t->dval = v;
    return t;
}

TokInfo *mk_str_tok(char *s, int line, int col) {
    TokInfo *t = alloc_tok(line, col);
    t->text = s;
    return t;
}

Node *mk_node(NodeKind kind, int line, int col) {
    Node *n = (Node *)calloc(1, sizeof(Node));
    if (!n) { fprintf(stderr, "[Parser] Out of memory\n"); exit(1); }
    n->kind   = kind;
    n->line   = line;
    n->col    = col;
    n->sym_id = -1;
    return n;
}

Node *append_node(Node *head, Node *item) {
    if (!item) return head;
    if (!head) return item;
    Node *cur = head;
    while (cur->next) cur = cur->next;
    cur->next = item;
    return head;
}

void free_ast(Node *n) {
    while (n) {
        Node *next = n->next;
        free_ast(n->l);
        free_ast(n->r);
        free_ast(n->cond);
        free_ast(n->then_b);
        free_ast(n->else_b);
        free_ast(n->body);
        free_ast(n->init);
        free_ast(n->args);
        if (n->str_val) free(n->str_val);
        free(n);
        n = next;
    }
}

const char *type_name(ValType t) {
    switch (t) {
        case TY_VOID:   return "void";
        case TY_INT:    return "int";
        case TY_DOUBLE: return "double";
        case TY_BOOL:   return "bool";
        case TY_STRING: return "string";
        case TY_ERROR:  return "<error>";
    }
    return "?";
}

const char *op_name(OpKind op) {
    switch (op) {
        case OP_ADD: return "+";
        case OP_SUB: return "-";
        case OP_MUL: return "*";
        case OP_DIV: return "/";
        case OP_MOD: return "%";
        case OP_LT:  return "<";
        case OP_LE:  return "<=";
        case OP_GT:  return ">";
        case OP_GE:  return ">=";
        case OP_EQ:  return "==";
        case OP_NE:  return "!=";
        case OP_AND: return "&&";
        case OP_OR:  return "||";
        case OP_NEG: return "u-";
        case OP_POS: return "u+";
        case OP_NOT: return "!";
        case OP_NONE: return "";
    }
    return "?";
}

static Node *mk_bin(OpKind op, Node *l, Node *r, int line, int col) {
    Node *n = mk_node(N_BIN, line, col);
    n->op = op;
    n->l  = l;
    n->r  = r;
    return n;
}

static Node *mk_unary(OpKind op, Node *operand, int line, int col) {
    Node *n = mk_node(N_UNARY, line, col);
    n->op = op;
    n->l  = operand;
    return n;
}
%}

%define parse.error detailed
%locations
%expect 0

%union {
    Node    *node;
    TokInfo *tinfo;
    int      vtype;
}

%token <tinfo> TOK_NUM      "integer literal"
%token <tinfo> TOK_FLOAT    "double literal"
%token <tinfo> TOK_IDENT    "identifier"
%token <tinfo> TOK_STRING   "string literal"

%token TOK_INT      "int"
%token TOK_DOUBLE   "double"
%token TOK_BOOL     "bool"
%token TOK_TRUE     "true"
%token TOK_FALSE    "false"
%token TOK_PRINT    "print"
%token TOK_IF       "if"
%token TOK_ELSE     "else"
%token TOK_WHILE    "while"

%token TOK_PLUS     "'+'"
%token TOK_MINUS    "'-'"
%token TOK_STAR     "'*'"
%token TOK_SLASH    "'/'"
%token TOK_MOD      "'%'"
%token TOK_EQUAL    "'='"
%token TOK_LT       "'<'"
%token TOK_LE       "'<='"
%token TOK_GT       "'>'"
%token TOK_GE       "'>='"
%token TOK_EQEQ     "'=='"
%token TOK_NEQ      "'!='"
%token TOK_AND      "'&&'"
%token TOK_OR       "'||'"
%token TOK_NOT      "'!'"
%token TOK_LPAREN   "'('"
%token TOK_RPAREN   "')'"
%token TOK_LBRACE   "'{'"
%token TOK_RBRACE   "'}'"
%token TOK_COMMA    "','"
%token TOK_SEMI     "';'"

/* Explicit resolution for dangling-else only (rest uses stratified rules) */
%precedence LOWER_THAN_ELSE
%precedence TOK_ELSE

%type <node>  program stmt_list stmt block decl decl_tail assign_stmt
%type <node>  print_stmt print_args print_arg if_stmt while_stmt
%type <node>  expr or_expr and_expr eq_expr rel_expr add_expr mul_expr unary_expr primary
%type <vtype> type_spec

%%

program
    : stmt_list
        {
            Node *root = mk_node(N_BLOCK, 1, 1);
            root->body = $1;
            g_program_root = root;
            $$ = root;
        }
    | %empty
        {
            Node *root = mk_node(N_BLOCK, 1, 1);
            g_program_root = root;
            $$ = root;
        }
    ;

stmt_list
    : stmt              { $$ = $1; }
    | stmt_list stmt    { $$ = append_node($1, $2); }
    ;

stmt
    : decl              { $$ = $1; }
    | assign_stmt       { $$ = $1; }
    | print_stmt        { $$ = $1; }
    | if_stmt           { $$ = $1; }
    | while_stmt        { $$ = $1; }
    | block             { $$ = $1; }
    | TOK_SEMI          { $$ = NULL; }
    | error TOK_SEMI    { yyerrok; $$ = NULL; }
    ;

block
    : TOK_LBRACE stmt_list TOK_RBRACE
        {
            Node *b = mk_node(N_BLOCK, @1.first_line, @1.first_column);
            b->body = $2;
            $$ = b;
        }
    | TOK_LBRACE TOK_RBRACE
        {
            Node *b = mk_node(N_BLOCK, @1.first_line, @1.first_column);
            $$ = b;
        }
    ;

type_spec
    : TOK_INT           { $$ = TY_INT; }
    | TOK_DOUBLE        { $$ = TY_DOUBLE; }
    | TOK_BOOL          { $$ = TY_BOOL; }
    ;

decl
    : type_spec TOK_IDENT decl_tail TOK_SEMI
        {
            Node *d = mk_node(N_DECL, $2->line, $2->col);
            d->decl_type = (ValType)$1;
            snprintf(d->name, sizeof(d->name), "%s", $2->text);
            d->init = $3;
            $$ = d;
        }
    ;

decl_tail
    : %empty            { $$ = NULL; }
    | TOK_EQUAL expr    { $$ = $2; }
    ;

assign_stmt
    : TOK_IDENT TOK_EQUAL expr TOK_SEMI
        {
            Node *a = mk_node(N_ASSIGN, $1->line, $1->col);
            snprintf(a->name, sizeof(a->name), "%s", $1->text);
            a->l = $3;
            $$ = a;
        }
    ;

print_stmt
    : TOK_PRINT TOK_LPAREN print_args TOK_RPAREN TOK_SEMI
        {
            Node *p = mk_node(N_PRINT, @1.first_line, @1.first_column);
            p->args = $3;
            $$ = p;
        }
    | TOK_PRINT TOK_LPAREN TOK_RPAREN TOK_SEMI
        {
            Node *p = mk_node(N_PRINT, @1.first_line, @1.first_column);
            $$ = p;
        }
    ;

print_args
    : print_arg                     { $$ = $1; }
    | print_args TOK_COMMA print_arg { $$ = append_node($1, $3); }
    ;

print_arg
    : TOK_STRING
        {
            Node *s = mk_node(N_STR_LIT, $1->line, $1->col);
            s->val_type = TY_STRING;
            s->str_val  = strdup($1->text);
            $$ = s;
        }
    | expr
        {
            $$ = $1;
        }
    ;

if_stmt
    : TOK_IF TOK_LPAREN expr TOK_RPAREN stmt %prec LOWER_THAN_ELSE
        {
            Node *n = mk_node(N_IF, @1.first_line, @1.first_column);
            n->cond   = $3;
            n->then_b = $5;
            $$ = n;
        }
    | TOK_IF TOK_LPAREN expr TOK_RPAREN stmt TOK_ELSE stmt
        {
            Node *n = mk_node(N_IF, @1.first_line, @1.first_column);
            n->cond   = $3;
            n->then_b = $5;
            n->else_b = $7;
            $$ = n;
        }
    ;

while_stmt
    : TOK_WHILE TOK_LPAREN expr TOK_RPAREN stmt
        {
            Node *w = mk_node(N_WHILE, @1.first_line, @1.first_column);
            w->cond = $3;
            w->body = $5;
            $$ = w;
        }
    ;

expr
    : or_expr           { $$ = $1; }
    ;

or_expr
    : and_expr                      { $$ = $1; }
    | or_expr TOK_OR and_expr       { $$ = mk_bin(OP_OR, $1, $3, $1->line, $1->col); }
    ;

and_expr
    : eq_expr                       { $$ = $1; }
    | and_expr TOK_AND eq_expr      { $$ = mk_bin(OP_AND, $1, $3, $1->line, $1->col); }
    ;

eq_expr
    : rel_expr                      { $$ = $1; }
    | eq_expr TOK_EQEQ rel_expr     { $$ = mk_bin(OP_EQ, $1, $3, $1->line, $1->col); }
    | eq_expr TOK_NEQ  rel_expr     { $$ = mk_bin(OP_NE, $1, $3, $1->line, $1->col); }
    ;

rel_expr
    : add_expr                      { $$ = $1; }
    | rel_expr TOK_LT add_expr      { $$ = mk_bin(OP_LT, $1, $3, $1->line, $1->col); }
    | rel_expr TOK_LE add_expr      { $$ = mk_bin(OP_LE, $1, $3, $1->line, $1->col); }
    | rel_expr TOK_GT add_expr      { $$ = mk_bin(OP_GT, $1, $3, $1->line, $1->col); }
    | rel_expr TOK_GE add_expr      { $$ = mk_bin(OP_GE, $1, $3, $1->line, $1->col); }
    ;

add_expr
    : mul_expr                      { $$ = $1; }
    | add_expr TOK_PLUS  mul_expr   { $$ = mk_bin(OP_ADD, $1, $3, $1->line, $1->col); }
    | add_expr TOK_MINUS mul_expr   { $$ = mk_bin(OP_SUB, $1, $3, $1->line, $1->col); }
    ;

mul_expr
    : unary_expr                    { $$ = $1; }
    | mul_expr TOK_STAR  unary_expr { $$ = mk_bin(OP_MUL, $1, $3, $1->line, $1->col); }
    | mul_expr TOK_SLASH unary_expr { $$ = mk_bin(OP_DIV, $1, $3, $1->line, $1->col); }
    | mul_expr TOK_MOD   unary_expr { $$ = mk_bin(OP_MOD, $1, $3, $1->line, $1->col); }
    ;

unary_expr
    : TOK_MINUS unary_expr          { $$ = mk_unary(OP_NEG, $2, @1.first_line, @1.first_column); }
    | TOK_PLUS  unary_expr          { $$ = mk_unary(OP_POS, $2, @1.first_line, @1.first_column); }
    | TOK_NOT   unary_expr          { $$ = mk_unary(OP_NOT, $2, @1.first_line, @1.first_column); }
    | primary                       { $$ = $1; }
    ;

primary
    : TOK_IDENT
        {
            Node *v = mk_node(N_VAR, $1->line, $1->col);
            snprintf(v->name, sizeof(v->name), "%s", $1->text);
            $$ = v;
        }
    | TOK_NUM
        {
            Node *n = mk_node(N_INT_LIT, $1->line, $1->col);
            n->val_type = TY_INT;
            n->ival     = $1->ival;
            $$ = n;
        }
    | TOK_FLOAT
        {
            Node *n = mk_node(N_DBL_LIT, $1->line, $1->col);
            n->val_type = TY_DOUBLE;
            n->dval     = $1->dval;
            $$ = n;
        }
    | TOK_TRUE
        {
            Node *n = mk_node(N_BOOL_LIT, @1.first_line, @1.first_column);
            n->val_type = TY_BOOL;
            n->ival     = 1;
            $$ = n;
        }
    | TOK_FALSE
        {
            Node *n = mk_node(N_BOOL_LIT, @1.first_line, @1.first_column);
            n->val_type = TY_BOOL;
            n->ival     = 0;
            $$ = n;
        }
    | TOK_LPAREN expr TOK_RPAREN
        {
            $$ = $2;
        }
    ;

%%

void yyerror(const char *msg) {
    g_syntax_errors++;
    fprintf(stderr, "  ERR  line %d:%d  syntax error: %s\n",
            yylloc.first_line, yylloc.first_column, msg);
}
