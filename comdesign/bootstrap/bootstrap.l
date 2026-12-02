%{
/*=============================================================================
 * MiniC+ Bootstrap Lexical Analyzer (Flex)
 * Preserves Lexer/lexer.l (00H..09H) and parser/parser.l (0AH..0DH)
 * and extends the token set (0EH..22H) with double, float literals, bool,
 * print, if/else, while, relational/logical ops, braces, and string literals.
 *=============================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "ast.h"
#include "bootstrap.tab.h"

TokenRecord g_tokens[MAX_TOKENS];
int         g_token_count   = 0;
int         g_invalid_chars = 0;
int         g_col           = 1;

static int  g_comment_start_line = 1;

void reset_lexer_state(void) {
    g_token_count   = 0;
    g_invalid_chars = 0;
    g_col           = 1;
}

void record_token(int id, const char *name, const char *lex,
                  unsigned char val, int line, int col) {
    if (g_token_count < MAX_TOKENS) {
        TokenRecord *t = &g_tokens[g_token_count];
        t->line     = line;
        t->col      = col;
        t->token_id = id;
        snprintf(t->token_name, sizeof(t->token_name), "%s", name);
        snprintf(t->lexeme, sizeof(t->lexeme), "%s", lex);
        t->val_byte = val;
        t->mem_addr = MEM_BASE_8085 + (unsigned int)(g_token_count * 2);
        g_token_count++;
    }
}

static char *dup_span(const char *s, size_t len) {
    char *p = (char *)malloc(len + 1);
    if (!p) {
        fprintf(stderr, "[Lexer] Out of memory\n");
        exit(1);
    }
    memcpy(p, s, len);
    p[len] = '\0';
    return p;
}

static char *unescape_string(const char *src, size_t len) {
    /* src starts and ends with '"' */
    char *out = (char *)malloc(len + 1);
    if (!out) {
        fprintf(stderr, "[Lexer] Out of memory\n");
        exit(1);
    }
    size_t j = 0;
    for (size_t i = 1; i + 1 < len; i++) {
        if (src[i] == '\\' && i + 2 < len) {
            i++;
            switch (src[i]) {
                case 'n':  out[j++] = '\n'; break;
                case 't':  out[j++] = '\t'; break;
                case 'r':  out[j++] = '\r'; break;
                case '\\': out[j++] = '\\'; break;
                case '"':  out[j++] = '"';  break;
                default:   out[j++] = src[i]; break;
            }
        } else {
            out[j++] = src[i];
        }
    }
    out[j] = '\0';
    return out;
}

#define ADVANCE_COL() do { yylloc.first_line = yylineno; yylloc.first_column = g_col; g_col += yyleng; } while (0)
%}

%option noyywrap
%option nounput
%option noinput
%option yylineno

%x COMMENT

DIGIT       [0-9]
EXP         ([eE][+-]?{DIGIT}+)
DBL_LIT     (({DIGIT}+\.{DIGIT}*{EXP}?)|(\.{DIGIT}+{EXP}?)|({DIGIT}+{EXP}))
INT_LIT     {DIGIT}+
LETTER      [a-zA-Z_]
IDENT       {LETTER}[a-zA-Z0-9_]*
WS          [ \t\r]+
STR_LIT     \"([^\"\\\n]|\\.)*\"
C_HASH      #[^\r\n]*
C_SLASH     "//"[^\r\n]*

%%

\n              { g_col = 1; }
{WS}            { g_col += yyleng; }
{C_HASH}        { g_col += yyleng; }
{C_SLASH}       { g_col += yyleng; }

"/*"            { g_comment_start_line = yylineno; g_col += 2; BEGIN(COMMENT); }
<COMMENT>"*/"   { g_col += 2; BEGIN(INITIAL); }
<COMMENT>\n     { g_col = 1; }
<COMMENT>.      { g_col += 1; }
<COMMENT><<EOF>> {
                    fprintf(stderr, "[Lexer Error] Line %d: Unterminated block comment\n",
                            g_comment_start_line);
                    g_invalid_chars++;
                    BEGIN(INITIAL);
                }

"int"           { ADVANCE_COL(); record_token(HEX_INT,    "TOK_INT",    yytext, 0x00, yylineno, yylloc.first_column); return TOK_INT;    }
"double"        { ADVANCE_COL(); record_token(HEX_DOUBLE, "TOK_DOUBLE", yytext, 0x00, yylineno, yylloc.first_column); return TOK_DOUBLE; }
"bool"          { ADVANCE_COL(); record_token(HEX_BOOL,   "TOK_BOOL",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_BOOL;   }
"true"          { ADVANCE_COL(); record_token(HEX_TRUE,   "TOK_TRUE",   yytext, 0x01, yylineno, yylloc.first_column); return TOK_TRUE;   }
"false"         { ADVANCE_COL(); record_token(HEX_FALSE,  "TOK_FALSE",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_FALSE;  }
"print"         { ADVANCE_COL(); record_token(HEX_PRINT,  "TOK_PRINT",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_PRINT;  }
"if"            { ADVANCE_COL(); record_token(HEX_IF,     "TOK_IF",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_IF;     }
"else"          { ADVANCE_COL(); record_token(HEX_ELSE,   "TOK_ELSE",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_ELSE;   }
"while"         { ADVANCE_COL(); record_token(HEX_WHILE,  "TOK_WHILE",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_WHILE;  }

"=="            { ADVANCE_COL(); record_token(HEX_EQEQ,   "TOK_EQEQ",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_EQEQ;   }
"!="            { ADVANCE_COL(); record_token(HEX_NEQ,    "TOK_NEQ",    yytext, 0x00, yylineno, yylloc.first_column); return TOK_NEQ;    }
"<="            { ADVANCE_COL(); record_token(HEX_LE,     "TOK_LE",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_LE;     }
">="            { ADVANCE_COL(); record_token(HEX_GE,     "TOK_GE",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_GE;     }
"&&"            { ADVANCE_COL(); record_token(HEX_AND,    "TOK_AND",    yytext, 0x00, yylineno, yylloc.first_column); return TOK_AND;    }
"||"            { ADVANCE_COL(); record_token(HEX_OR,     "TOK_OR",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_OR;     }

"+"             { ADVANCE_COL(); record_token(HEX_PLUS,   "TOK_PLUS",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_PLUS;   }
"-"             { ADVANCE_COL(); record_token(HEX_MINUS,  "TOK_MINUS",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_MINUS;  }
"*"             { ADVANCE_COL(); record_token(HEX_STAR,   "TOK_STAR",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_STAR;   }
"/"             { ADVANCE_COL(); record_token(HEX_SLASH,  "TOK_SLASH",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_SLASH;  }
"%"             { ADVANCE_COL(); record_token(HEX_MOD,    "TOK_MOD",    yytext, 0x00, yylineno, yylloc.first_column); return TOK_MOD;    }
"="             { ADVANCE_COL(); record_token(HEX_EQUAL,  "TOK_EQUAL",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_EQUAL;  }
"<"             { ADVANCE_COL(); record_token(HEX_LT,     "TOK_LT",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_LT;     }
">"             { ADVANCE_COL(); record_token(HEX_GT,     "TOK_GT",     yytext, 0x00, yylineno, yylloc.first_column); return TOK_GT;     }
"!"             { ADVANCE_COL(); record_token(HEX_NOT,    "TOK_NOT",    yytext, 0x00, yylineno, yylloc.first_column); return TOK_NOT;    }
"("             { ADVANCE_COL(); record_token(HEX_LPAREN, "TOK_LPAREN", yytext, 0x00, yylineno, yylloc.first_column); return TOK_LPAREN; }
")"             { ADVANCE_COL(); record_token(HEX_RPAREN, "TOK_RPAREN", yytext, 0x00, yylineno, yylloc.first_column); return TOK_RPAREN; }
"{"             { ADVANCE_COL(); record_token(HEX_LBRACE, "TOK_LBRACE", yytext, 0x00, yylineno, yylloc.first_column); return TOK_LBRACE; }
"}"             { ADVANCE_COL(); record_token(HEX_RBRACE, "TOK_RBRACE", yytext, 0x00, yylineno, yylloc.first_column); return TOK_RBRACE; }
","             { ADVANCE_COL(); record_token(HEX_COMMA,  "TOK_COMMA",  yytext, 0x00, yylineno, yylloc.first_column); return TOK_COMMA;  }
";"             { ADVANCE_COL(); record_token(HEX_SEMI,   "TOK_SEMI",   yytext, 0x00, yylineno, yylloc.first_column); return TOK_SEMI;   }

{DBL_LIT}       {
                    ADVANCE_COL();
                    double dv = strtod(yytext, NULL);
                    yylval.tinfo = mk_dbl_tok(dv, yylineno, yylloc.first_column);
                    /* Store integer truncation mod 256 in 8085 byte preview */
                    unsigned char preview = (unsigned char)((long long)dv & 0xFF);
                    record_token(HEX_FLOAT, "TOK_FLOAT", yytext, preview, yylineno, yylloc.first_column);
                    return TOK_FLOAT;
                }

{INT_LIT}       {
                    ADVANCE_COL();
                    errno = 0;
                    long long iv = strtoll(yytext, NULL, 10);
                    if (errno == ERANGE) {
                        fprintf(stderr, "[Lexer Warning] Line %d:%d: Integer '%s' overflows 64-bit signed range\n",
                                yylineno, yylloc.first_column, yytext);
                    }
                    yylval.tinfo = mk_int_tok(iv, yylineno, yylloc.first_column);
                    record_token(HEX_NUM, "TOK_NUM", yytext, (unsigned char)(iv & 0xFF), yylineno, yylloc.first_column);
                    return TOK_NUM;
                }

{STR_LIT}       {
                    ADVANCE_COL();
                    char *decoded = unescape_string(yytext, (size_t)yyleng);
                    yylval.tinfo = mk_str_tok(decoded, yylineno, yylloc.first_column);
                    record_token(HEX_STRING, "TOK_STRING", yytext, (unsigned char)(strlen(decoded) & 0xFF),
                                 yylineno, yylloc.first_column);
                    return TOK_STRING;
                }

{IDENT}         {
                    ADVANCE_COL();
                    yylval.tinfo = mk_str_tok(dup_span(yytext, (size_t)yyleng), yylineno, yylloc.first_column);
                    record_token(HEX_IDENT, "TOK_IDENT", yytext, (unsigned char)yytext[0],
                                 yylineno, yylloc.first_column);
                    return TOK_IDENT;
                }

.               {
                    ADVANCE_COL();
                    fprintf(stderr, "[Lexer Error] Line %d:%d: Unrecognized character '%c' (0x%02X)\n",
                            yylineno, yylloc.first_column, yytext[0], (unsigned char)yytext[0]);
                    g_invalid_chars++;
                }

<<EOF>>         {
                    record_token(HEX_EOF, "TOK_EOF", "$/EOF", 0x00, yylineno, g_col);
                    return 0;
                }

%%
