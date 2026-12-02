#ifndef MINIC_BOOTSTRAP_AST_H
#define MINIC_BOOTSTRAP_AST_H

#include <stddef.h>

/* ============================================================================
 * MiniC+ Bootstrap Compiler — Shared AST, Token, Symbol, and IR Types
 * Extends Lexer/lexer.l (00H..09H) and parser/parser.l (0AH..0DH)
 * with double, bool, print, if/else, while, relational/logical operators,
 * block scopes, semantic analysis, constant folding, TAC IR, VM & C/8085 codegen.
 * ============================================================================ */

#define MEM_BASE_8085 0x2800
#define VAR_BASE_8085 0x3800
#define MAX_TOKENS    4096
#define MAX_SYMS      512
#define MAX_SCOPES    64
#define MAX_TAC       8192

/* --- 8085-compatible Token Codes (00H..0DH preserved; 0EH..22H new) --- */
typedef enum {
    HEX_EOF    = 0x00,
    HEX_INT    = 0x01,
    HEX_IDENT  = 0x02,
    HEX_NUM    = 0x03,
    HEX_PLUS   = 0x04,
    HEX_MINUS  = 0x05,
    HEX_STAR   = 0x06,
    HEX_SLASH  = 0x07,
    HEX_EQUAL  = 0x08,
    HEX_SEMI   = 0x09,
    HEX_GT     = 0x0A,
    HEX_EQEQ   = 0x0B,
    HEX_LPAREN = 0x0C,
    HEX_RPAREN = 0x0D,
    /* New extended MiniC+ tokens */
    HEX_DOUBLE = 0x0E,
    HEX_FLOAT  = 0x0F,
    HEX_PRINT  = 0x10,
    HEX_IF     = 0x11,
    HEX_ELSE   = 0x12,
    HEX_WHILE  = 0x13,
    HEX_BOOL   = 0x14,
    HEX_TRUE   = 0x15,
    HEX_FALSE  = 0x16,
    HEX_LT     = 0x17,
    HEX_LE     = 0x18,
    HEX_GE     = 0x19,
    HEX_NEQ    = 0x1A,
    HEX_AND    = 0x1B,
    HEX_OR     = 0x1C,
    HEX_NOT    = 0x1D,
    HEX_MOD    = 0x1E,
    HEX_LBRACE = 0x1F,
    HEX_RBRACE = 0x20,
    HEX_COMMA  = 0x21,
    HEX_STRING = 0x22
} TokenHexId;

typedef struct {
    int           line;
    int           col;
    int           token_id;
    char          token_name[20];
    char          lexeme[128];
    unsigned char val_byte;
    unsigned int  mem_addr;
} TokenRecord;

typedef enum {
    TY_VOID = 0,
    TY_INT,
    TY_DOUBLE,
    TY_BOOL,
    TY_STRING,
    TY_ERROR
} ValType;

typedef enum {
    OP_NONE = 0,
    OP_ADD,
    OP_SUB,
    OP_MUL,
    OP_DIV,
    OP_MOD,
    OP_LT,
    OP_LE,
    OP_GT,
    OP_GE,
    OP_EQ,
    OP_NE,
    OP_AND,
    OP_OR,
    OP_NEG,
    OP_POS,
    OP_NOT
} OpKind;

typedef enum {
    N_BLOCK = 0,
    N_DECL,
    N_ASSIGN,
    N_PRINT,
    N_PRINT_ARG,
    N_IF,
    N_WHILE,
    N_VAR,
    N_INT_LIT,
    N_DBL_LIT,
    N_BOOL_LIT,
    N_STR_LIT,
    N_UNARY,
    N_BIN,
    N_CAST
} NodeKind;

typedef struct Node {
    NodeKind     kind;
    int          line;
    int          col;
    ValType      val_type;
    ValType      decl_type;
    OpKind       op;
    char         name[64];
    char        *str_val;
    long long    ival;
    double       dval;
    int          sym_id;
    int          var_addr;
    struct Node *l;
    struct Node *r;
    struct Node *cond;
    struct Node *then_b;
    struct Node *else_b;
    struct Node *body;
    struct Node *init;
    struct Node *args;
    struct Node *next;
} Node;

typedef struct {
    char      *text;
    long long  ival;
    double     dval;
    int        line;
    int        col;
} TokInfo;

typedef struct {
    int        id;
    char       name[64];
    ValType    type;
    int        scope_depth;
    int        line;
    int        addr_8085;
    int        has_init;
    char       init_desc[160];
    int        runtime_set;
    long long  runtime_i;
    double     runtime_d;
} SymEntry;

/* --- Three-Address Code (TAC) IR --- */
typedef enum {
    TAC_NOP = 0,
    TAC_LOAD_INT,
    TAC_LOAD_DBL,
    TAC_LOAD_BOOL,
    TAC_LOAD_STR,
    TAC_LOAD_VAR,
    TAC_STORE_VAR,
    TAC_I2D,
    TAC_D2I,
    TAC_B2I,
    TAC_B2D,
    TAC_I2B,
    TAC_D2B,
    TAC_NEG_I,
    TAC_NEG_D,
    TAC_NOT,
    TAC_ADD_I,
    TAC_SUB_I,
    TAC_MUL_I,
    TAC_DIV_I,
    TAC_MOD_I,
    TAC_ADD_D,
    TAC_SUB_D,
    TAC_MUL_D,
    TAC_DIV_D,
    TAC_LT_I,
    TAC_LE_I,
    TAC_GT_I,
    TAC_GE_I,
    TAC_EQ_I,
    TAC_NE_I,
    TAC_LT_D,
    TAC_LE_D,
    TAC_GT_D,
    TAC_GE_D,
    TAC_EQ_D,
    TAC_NE_D,
    TAC_LABEL,
    TAC_JMP,
    TAC_JZ,
    TAC_PRINT_INT,
    TAC_PRINT_DBL,
    TAC_PRINT_BOOL,
    TAC_PRINT_STR,
    TAC_PRINT_SPACE,
    TAC_PRINT_NL
} TacOp;

typedef struct {
    TacOp      op;
    int        dst_is_sym;  /* 1 = sym_id, 0 = temp id, -1 = label/unused */
    int        dst;
    int        src1_is_sym; /* 1 = sym_id, 0 = temp id, 2 = inline imm */
    int        src1;
    int        src2_is_sym;
    int        src2;
    long long  imm_i;
    double     imm_d;
    char      *imm_s;
    int        label;
    int        line;
} TacInstr;

typedef struct {
    TacInstr code[MAX_TAC];
    int      count;
    int      num_temps;
    int      num_labels;
} TacProgram;

/* --- Lexer shared state (bootstrap.l) --- */
extern TokenRecord g_tokens[MAX_TOKENS];
extern int         g_token_count;
extern int         g_invalid_chars;
extern int         g_col;
extern void        record_token(int id, const char *name, const char *lex,
                                unsigned char val, int line, int col);
extern TokInfo    *mk_int_tok(long long v, int line, int col);
extern TokInfo    *mk_dbl_tok(double v, int line, int col);
extern TokInfo    *mk_str_tok(char *s, int line, int col);
extern void        reset_lexer_state(void);

/* --- AST & Parser state (bootstrap.y) --- */
extern Node       *g_program_root;
extern int         g_syntax_errors;
extern Node       *mk_node(NodeKind kind, int line, int col);
extern Node       *append_node(Node *head, Node *item);
extern void        free_ast(Node *n);
extern const char *type_name(ValType t);
extern const char *op_name(OpKind op);

/* --- Semantic Analysis & Optimization (sema.c) --- */
extern SymEntry    g_syms[MAX_SYMS];
extern int         g_sym_count;
extern int         g_sema_errors;
extern int         g_sema_warnings;
extern int         g_folds_applied;
extern int         analyze_program(Node *root, int enable_opt);
extern void        print_ast(const Node *root);
extern void        print_symbol_table(void);

/* --- TAC IR Generation & Virtual Machine (ir_vm.c) --- */
extern void        generate_tac(const Node *root, TacProgram *prog);
extern void        print_tac(const TacProgram *prog);
extern int         execute_tac_vm(const TacProgram *prog, int trace_steps, int quiet_output);

/* --- Target Code Emitters (codegen.c) --- */
extern int         emit_c_program(const Node *root, const char *out_path);
extern int         emit_8085_program(const Node *root, int quiet);

#endif /* MINIC_BOOTSTRAP_AST_H */
