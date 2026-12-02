%{
/*=================================================================
 * MiniC Syntax Parser  (Flex + Bison Implementation)
 * Target: Compiler Design Laboratory
 *
 * Scanner front-end of the parser package. Recognizes the extended
 * MiniC token set (base tokens 00H-09H plus the relational/grouping
 * additions 0AH-0DH) and keeps an 8085-compatible 2-byte token layer
 * in memory so the output stays verifiable against Lexer/lexer.l.
 *
 * Extended tokens (vs. the standalone lexer):
 *   0AH = TOK_GT     '>'     (relational: greater-than)
 *   0BH = TOK_EQEQ   '=='    (relational: equality test)
 *   0CH = TOK_LPAREN '('     (expression grouping
 *   0DH = TOK_RPAREN ')'     (expression grouping)
 *=================================================================*/

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parser.tab.h"

/* --- 8085 token layer (same 2-byte layout as Lexer/lexer.l) ----- */
#define TOK_EOF     0
#define MEM_BASE 0x2800
#define MAX_TOKENS 1024

typedef struct {
    int           line;
    int           token_id;
    char          token_name[16];
    char          lexeme[64];
    unsigned char val_byte;
    unsigned int  mem_addr;
} TokenRecord;

static TokenRecord token_list[MAX_TOKENS];

int token_count   = 0;   /* tokens handed to the parser */
int invalid_chars = 0;   /* characters rejected by the scanner */

void record_token(int id, const char *name, const char *lex, unsigned char val) {
    if (token_count < MAX_TOKENS) {
        token_list[token_count].line      = yylineno;
        token_list[token_count].token_id  = id;
        strncpy(token_list[token_count].token_name, name, 15);
        strncpy(token_list[token_count].lexeme, lex, 63);
        token_list[token_count].val_byte  = val;
        token_list[token_count].mem_addr  = MEM_BASE + (token_count * 2);
        token_count++;
    }
}

char *dup_lexeme(void) {
    char *s = (char *)malloc(yyleng + 1);
    if (s) strcpy(s, yytext);
    return s;
}

%}

%option noyywrap
%option nounput
%option noinput
%option yylineno

/* --- Regular Definitions (unchanged from Lexer/lexer.l) --- */
DIGIT       [0-9]
NUMBER      {DIGIT}+
LETTER      [a-zA-Z_]
IDENT       {LETTER}[a-zA-Z0-9_]*
WS          [ \t\r]+
COMMENT_HASH  #[^\r\n]*
COMMENT_SLASH "//"[^\r\n]*

%%

\n              { /* line tracking handled by yylineno */ }
{WS}            { /* skip whitespace */ }
{COMMENT_HASH}  { /* skip hash comments */ }
{COMMENT_SLASH} { /* skip slash comments */ }

"int"           { record_token(TOK_INT,   "TOK_INT",   yytext, 0x00); return TOK_INT;   }
"+"             { record_token(TOK_PLUS,  "TOK_PLUS",  yytext, 0x00); return TOK_PLUS;  }
"-"             { record_token(TOK_MINUS, "TOK_MINUS", yytext, 0x00); return TOK_MINUS; }
"*"             { record_token(TOK_STAR,  "TOK_STAR",  yytext, 0x00); return TOK_STAR;  }
"/"             { record_token(TOK_SLASH, "TOK_SLASH", yytext, 0x00); return TOK_SLASH; }
"=="            { record_token(TOK_EQEQ,  "TOK_EQEQ",  yytext, 0x00); return TOK_EQEQ;  }
"="             { record_token(TOK_EQUAL, "TOK_EQUAL", yytext, 0x00); return TOK_EQUAL; }
"("             { record_token(TOK_LPAREN,"TOK_LPAREN",yytext, 0x00); return TOK_LPAREN;}
")"             { record_token(TOK_RPAREN,"TOK_RPAREN",yytext, 0x00); return TOK_RPAREN;}
">"             { record_token(TOK_GT,    "TOK_GT",    yytext, 0x00); return TOK_GT;    }
";"             { record_token(TOK_SEMI,  "TOK_SEMI",  yytext, 0x00); return TOK_SEMI;  }

{NUMBER}        {
                    int val = atoi(yytext);
                    if (val > 255) {
                        fprintf(stderr, "[Warning] Line %d: Number %d overflows 8-bit unsigned range (0..255). Truncating to %d.\n",
                                yylineno, val, val & 0xFF);
                    }
                    yylval.tinfo = mk_num(val & 0xFF, yylineno);
                    record_token(TOK_NUM, "TOK_NUM", yytext, yylval.tinfo->ival);
                    return TOK_NUM;
                }

{IDENT}         {
                    /* Value byte stores ASCII code of first character */
                    yylval.tinfo = mk_ident(dup_lexeme(), yylineno);
                    record_token(TOK_IDENT, "TOK_IDENT", yytext, (unsigned char)yytext[0]);
                    return TOK_IDENT;
                }

.               {
                    fprintf(stderr, "[Lexer Error] Line %d: Unrecognized character '%c' (0x%02X)\n",
                            yylineno, yytext[0], (unsigned char)yytext[0]);
                    invalid_chars++;
                }

<<EOF>>         { record_token(TOK_EOF, "TOK_EOF", "$/EOF", 0x00); return 0; }

%%
