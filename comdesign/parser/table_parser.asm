; ==============================================================================
;           MINIC TABLE-DRIVEN (NON-RECURSIVE) LL(1) PARSER FOR 8085
; ==============================================================================
; Description:
;   An explicit, table-driven predictive LL(1) parser for the MiniC language.
;   Unlike the recursive-descent version (parser.asm) which maps each grammar
;   rule to a subroutine and uses the 8085 hardware call stack for recursion,
;   THIS version implements the classic Dragon-Book table-driven algorithm:
;
;     1. An explicit 2D Parsing Table matrix M[NonTerminal, Token] (at 3800H)
;     2. An explicit Pushdown Grammar Stack buffer (at 3900H)
;     3. A non-recursive loop that peeks the top-of-stack symbol X:
;        - If X is a terminal matching current lookahead -> POP X, ADVANCE token
;        - If X is a non-terminal -> LOOKUP rule M[X, lookahead], POP X,
;          and PUSH the production's RHS symbols in reverse order
;        - If X == EOF and lookahead == EOF -> ACCEPT (PARSE_OK = 01H)
;        - If table entry is 00H or mismatch -> SYNTAX ERROR (PARSE_OK = 00H)
;
; Grammar in strictly LL(1) Form:
;   1.  program           -> decl_or_stmt_list
;   2.  decl_or_stmt_list -> decl_or_stmt decl_or_stmt_list
;   3.  decl_or_stmt_list -> ε
;   4.  decl_or_stmt      -> decl ';'
;   5.  decl_or_stmt      -> stmt ';'
;   6.  decl              -> 'int' IDENT opt_init
;   7.  opt_init          -> '=' expr
;   8.  opt_init          -> ε
;   9.  stmt              -> IDENT '=' expr
;   10. expr              -> simple opt_rel
;   11. opt_rel           -> '>' simple
;   12. opt_rel           -> '==' simple
;   13. opt_rel           -> ε
;   14. simple            -> term simple_tail
;   15. simple_tail       -> '+' term simple_tail
;   16. simple_tail       -> '-' term simple_tail
;   17. simple_tail       -> ε
;   18. term              -> factor term_tail
;   19. term_tail         -> '*' factor term_tail
;   20. term_tail         -> '/' factor term_tail
;   21. term_tail         -> ε
;   22. factor            -> IDENT
;   23. factor            -> NUMBER
;   24. factor            -> '(' expr ')'
;
; Memory Layout:
;   2000H - 27FFH : Input MiniC Source Code (ASCII, null-terminated 00H)
;   2800H - 2FFFH : Scanned Token Stream (2 bytes per token: [Type, Value])
;   3000H - 37FFH : Parallel Line Table (1 byte per token)
;   3800H - 38CFH : 2D LL(1) Parsing Table Matrix (13 rows x 16 cols = 208 bytes)
;   3900H - 39FFH : Grammar Pushdown Stack Buffer (grows upward from 3900H)
;   4000H - 4EFFH : Table-Driven Parser Executable Code (Entry Point: 4000H)
;   7F00H - 7F13H : Scanner State Variables
;   7F20H - 7F2FH : Parser State & Results (PARSE_OK, STMT_CNT, NODE_CNT, etc.)
;   7F30H - 7F31H : STK_PTR (Pointer to top of pushdown grammar stack)
;   FFFFH (down)  : 8085 Hardware Stack (used for normal subroutine CALL/RET)
;
; Simulator Inspection Scoreboard (7F20H+):
;   7F20H PARSE_OK  : 01H = syntax accepted, 00H = syntax error found
;   7F21H STMT_CNT  : number of statements/declarations parsed
;   7F22H NODE_CNT  : parse steps (matched terminals + expanded nonterminals)
;   7F23H DEPTH     : current grammar stack depth
;   7F24H MAX_DEPTH : peak grammar stack depth during parsing
;   7F25H PARSE_PTR : token stream read pointer
;   7F29H ERR_TOK   : type code of unexpected lookahead (if error)
;   7F2AH ERR_LINE  : source line number of error
;   7F2BH ERR_ADDR  : address of offending token record in 2800H stream
;   7F30H STK_PTR   : top-of-stack memory address in the 3900H buffer
; ==============================================================================

; ---------------------------------------------------------------- Memory Bases
SRC_BASE    EQU 2000H    ; source code buffer
TOK_BASE    EQU 2800H    ; token stream output
LINE_TBL    EQU 3000H    ; token line table
STACK_BASE  EQU 3900H    ; pushdown grammar stack buffer

; ------------------------------------------------------------- Terminal Tokens
TOK_EOF     EQU 00H      ; '$' end-of-input sentinel
TOK_INT     EQU 01H      ; 'int' keyword
TOK_IDENT   EQU 02H      ; identifier variable
TOK_NUM     EQU 03H      ; numeric constant (0..255)
TOK_PLUS    EQU 04H      ; '+'
TOK_MINUS   EQU 05H      ; '-'
TOK_STAR    EQU 06H      ; '*'
TOK_SLASH   EQU 07H      ; '/'
TOK_EQUAL   EQU 08H      ; '='
TOK_SEMI    EQU 09H      ; ';'
TOK_GT      EQU 0AH      ; '>'
TOK_EQEQ    EQU 0BH      ; '=='
TOK_LPAREN  EQU 0CH      ; '('
TOK_RPAREN  EQU 0DH      ; ')'

; ---------------------------------------------------------- Non-Terminal Codes
; Nonterminals are assigned IDs >= 10H to clearly distinguish them from tokens.
NT_PROGRAM  EQU 10H      ; Start Symbol: Program
NT_DS_LIST  EQU 11H      ; DeclOrStmtList
NT_DS       EQU 12H      ; DeclOrStmt
NT_DECL     EQU 13H      ; Decl
NT_OPT_INIT EQU 14H      ; OptInit
NT_STMT     EQU 15H      ; Stmt
NT_EXPR     EQU 16H      ; Expr
NT_OPT_REL  EQU 17H      ; OptRel
NT_SIMPLE   EQU 18H      ; Simple
NT_SIM_TAIL EQU 19H      ; SimpleTail
NT_TERM     EQU 1AH      ; Term
NT_TRM_TAIL EQU 1BH      ; TermTail
NT_FACTOR   EQU 1CH      ; Factor

; ------------------------------------------------------------ State Addresses
SRC_PTR     EQU 7F00H    ; 2 bytes: source read pointer
TOK_PTR     EQU 7F02H    ; 2 bytes: token write pointer
TOK_CNT     EQU 7F04H    ; 1 byte:  scanned token count
LINE_NUM    EQU 7F05H    ; 1 byte:  current scanner line
CUR_TYPE    EQU 7F06H    ; 1 byte:  current token type
CUR_VAL     EQU 7F07H    ; 1 byte:  current token value
CUR_NAME    EQU 7F08H    ; 9 bytes: identifier buffer
LNW_PTR     EQU 7F12H    ; 2 bytes: line-table write pointer

PARSE_OK    EQU 7F20H    ; 1 byte:  01H = ACCEPT, 00H = REJECT
STMT_CNT    EQU 7F21H    ; 1 byte:  completed statement counter
NODE_CNT    EQU 7F22H    ; 1 byte:  parse step counter
DEPTH       EQU 7F23H    ; 1 byte:  current grammar stack depth
MAX_DEPTH   EQU 7F24H    ; 1 byte:  peak grammar stack depth
PARSE_PTR   EQU 7F25H    ; 2 bytes: token stream read pointer
LINE_PTR    EQU 7F27H    ; 2 bytes: line table read pointer
ERR_TOK     EQU 7F29H    ; 1 byte:  unexpected token ID
ERR_LINE    EQU 7F2AH    ; 1 byte:  error source line
ERR_ADDR    EQU 7F2BH    ; 2 bytes: address of offending token
LD_TYPE     EQU 7F2DH    ; 1 byte:  lookahead token type
LD_VAL      EQU 7F2EH    ; 1 byte:  lookahead token value
LD_LINE     EQU 7F2FH    ; 1 byte:  lookahead token line
STK_PTR     EQU 7F30H    ; 2 bytes: pointer to top of pushdown stack

; ------------------------------------------------------------------------------
;                       EMBEDDED DEFAULT SOURCE PROGRAM
;   Reference Program ("sample1.mc"). Can be modified in memory view at 2000H.
; ------------------------------------------------------------------------------
            ORG 2000H
SRC_DATA:   DB 2FH, 2FH, 20H, 53H, 61H, 6DH, 70H, 6CH, 65H, 20H, 31H, 3AH
            DB 20H, 52H, 65H, 66H, 65H, 72H, 65H, 6EH, 63H, 65H, 20H, 4DH
            DB 69H, 6EH, 69H, 43H, 20H, 50H, 72H, 6FH, 67H, 72H, 61H, 6DH
            DB 0AH, 69H, 6EH, 74H, 20H, 61H, 3BH, 0AH, 69H, 6EH, 74H, 20H
            DB 62H, 20H, 3DH, 20H, 35H, 3BH, 0AH, 69H, 6EH, 74H, 20H, 63H
            DB 20H, 3DH, 20H, 61H, 20H, 2AH, 20H, 62H, 20H, 2BH, 20H, 33H
            DB 3BH, 0AH, 69H, 6EH, 74H, 20H, 64H, 3BH, 0AH, 64H, 20H, 3DH
            DB 20H, 63H, 20H, 2DH, 20H, 62H, 20H, 2AH, 20H, 32H, 3BH, 0AH
            DB 00H

; ==============================================================================
;                  EXPLICIT 2D LL(1) PARSING TABLE (3800H)
;   Matrix Size: 13 Nonterminals x 16 Columns = 208 Bytes.
;   Index = ((NonTerminal - 10H) << 4) | (Lookahead_Token & 0FH)
;   Entry = Rule Number (01H..18H = 1..24), or 00H for Syntax Error.
; ==============================================================================
            ORG 3800H
PARSE_TABLE:
            ; Row 00: NT_PROGRAM (10H)
            DB 01H, 01H, 01H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 01: NT_DS_LIST (11H)
            DB 03H, 02H, 02H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 02: NT_DS (12H)
            DB 00H, 04H, 05H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 03: NT_DECL (13H)
            DB 00H, 06H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 04: NT_OPT_INIT (14H)
            DB 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 07H, 08H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 05: NT_STMT (15H)
            DB 00H, 00H, 09H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H

            ; Row 06: NT_EXPR (16H)
            DB 00H, 00H, 0AH, 0AH, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 0AH, 00H, 00H, 00H

            ; Row 07: NT_OPT_REL (17H)
            DB 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 0DH, 0BH, 0CH, 00H, 0DH, 00H, 00H

            ; Row 08: NT_SIMPLE (18H)
            DB 00H, 00H, 0EH, 0EH, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 0EH, 00H, 00H, 00H

            ; Row 09: NT_SIM_TAIL (19H)
            DB 00H, 00H, 00H, 00H, 0FH, 10H, 00H, 00H, 00H, 11H, 11H, 11H, 00H, 11H, 00H, 00H

            ; Row 10: NT_TERM (1AH)
            DB 00H, 00H, 12H, 12H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 12H, 00H, 00H, 00H

            ; Row 11: NT_TRM_TAIL (1BH)
            DB 00H, 00H, 00H, 00H, 15H, 15H, 13H, 14H, 00H, 15H, 15H, 15H, 00H, 15H, 00H, 00H

            ; Row 12: NT_FACTOR (1CH)
            DB 00H, 00H, 16H, 17H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 00H, 18H, 00H, 00H, 00H

; ==============================================================================
;                        MAIN ENTRY POINT (4000H)
; ==============================================================================
            ORG 4000H

START:
            ; 1. Initialize Hardware Stack Pointer for subroutine CALL/RET
            LXI SP, 0FFFFH

            ; 2. Initialize Scanner pointers
            LXI H, SRC_BASE
            SHLD SRC_PTR
            LXI H, TOK_BASE
            SHLD TOK_PTR
            LXI H, LINE_TBL
            SHLD LNW_PTR

            ; 3. Clear result flags and state counters
            XRA A
            STA TOK_CNT
            STA NODE_CNT
            STA STMT_CNT
            STA DEPTH
            STA MAX_DEPTH
            STA PARSE_OK
            STA ERR_TOK
            STA ERR_LINE
            STA ERR_ADDR
            STA ERR_ADDR+1

            ; 4. Scanner line starts at 1
            MVI A, 01H
            STA LINE_NUM

; ------------------------------------------------------------------------------
; PHASE A - LEXICAL SCANNING LOOP
; Scans source at 2000H into 2-byte token stream at 2800H and lines at 3000H.
; ------------------------------------------------------------------------------
SCAN_LOOP:
            CALL GET_NEXT_TOKEN

            ; Append (Type, Value) to token stream at TOK_PTR
            LHLD TOK_PTR
            LDA CUR_TYPE
            MOV M, A
            INX H
            LDA CUR_VAL
            MOV M, A
            INX H
            SHLD TOK_PTR

            ; Append line number to line table at LNW_PTR
            LHLD LNW_PTR
            LDA LINE_NUM
            MOV M, A
            INX H
            SHLD LNW_PTR

            ; Stop scanning when EOF (00H) is emitted
            LDA CUR_TYPE
            CPI TOK_EOF
            JZ SCAN_COMPLETE

            ; Count scanned token
            LDA TOK_CNT
            INR A
            STA TOK_CNT
            JMP SCAN_LOOP

; ------------------------------------------------------------------------------
; PHASE B - TABLE-DRIVEN LL(1) PARSING ENGINE
; Implements the non-recursive pushdown stack parsing loop.
; ------------------------------------------------------------------------------
SCAN_COMPLETE:
            ; 1. Reset token stream read pointer to 2800H
            LXI H, TOK_BASE
            SHLD PARSE_PTR
            LXI H, LINE_TBL
            SHLD LINE_PTR

            ; 2. Preload the first lookahead token
            CALL LD_TK

            ; 3. Initialize Pushdown Grammar Stack at 3900H
            LXI H, STACK_BASE
            SHLD STK_PTR

            ; Push bottom-of-stack sentinel TOK_EOF (00H = '$')
            MVI A, TOK_EOF
            CALL PUSH_STACK

            ; Push Start Symbol NT_PROGRAM (10H) onto stack
            MVI A, NT_PROGRAM
            CALL PUSH_STACK

; ------------------------------------------------------------------------------
; MAIN TABLE-DRIVEN PARSE LOOP
; ------------------------------------------------------------------------------
PARSE_LOOP:
            ; Check if pushdown stack is empty
            LHLD STK_PTR
            MOV A, L
            CPI 00H             ; Base is 3900H, so L=00H means empty
            JZ PARS_ACCEPT

            ; Peek at top symbol X on the pushdown stack
            CALL PEEK_STACK     ; A = X
            CPI TOK_EOF
            JNZ EVAL_SYMBOL

            ; Top of stack is TOK_EOF:
            ; If lookahead is also TOK_EOF, parsing is complete!
            LDA LD_TYPE
            CPI TOK_EOF
            JZ PARS_ACCEPT
            JMP PARS_ERROR      ; Unexpected trailing tokens

EVAL_SYMBOL:
            ; Check whether X is a Terminal (X < 10H) or Non-Terminal (X >= 10H)
            CPI 10H
            JNC EXPAND_NONTERMINAL

; --- Case 1: X is a Terminal Symbol ---
MATCH_TERMINAL:
            MOV B, A            ; B = expected terminal X
            LDA LD_TYPE         ; A = current lookahead token
            CMP B
            JNZ PARS_ERROR      ; Terminal mismatch -> syntax error

            ; Matched terminal! Pop X from the grammar stack
            CALL POP_STACK

            ; If matched token is semicolon (';'), increment statement counter
            MOV A, B
            CPI TOK_SEMI
            JNZ SKIP_STMT_INC
            LDA STMT_CNT
            INR A
            STA STMT_CNT

SKIP_STMT_INC:
            ; Advance to next input token
            CALL LD_TK

            ; Increment recognized node count
            LDA NODE_CNT
            INR A
            STA NODE_CNT
            JMP PARSE_LOOP

; --- Case 2: X is a Non-Terminal Symbol ---
EXPAND_NONTERMINAL:
            ; Look up M[X, LD_TYPE] in 2D Parse Table
            CALL TABLE_LOOKUP   ; Returns Rule # (1..24) in A, or 00H if error
            CPI 00H
            JZ PARS_ERROR       ; 00H is an empty/error table cell!

            ; Valid rule found! Save Rule # in C
            MOV C, A

            ; Increment parse tree node count
            LDA NODE_CNT
            INR A
            STA NODE_CNT

            ; Pop non-terminal X from the grammar stack
            CALL POP_STACK

            ; Push RHS of Rule C onto the grammar stack in reverse order
            MOV A, C
            CALL PUSH_RULE_RHS
            JMP PARSE_LOOP

; ------------------------------------------------------------------------------
; PARS_ACCEPT: Grammar derivation completed successfully.
; ------------------------------------------------------------------------------
PARS_ACCEPT:
            MVI A, 01H
            STA PARSE_OK        ; 01H = ACCEPTED
            HLT                 ; Execution finished! Inspect 7F20H+

; ------------------------------------------------------------------------------
; PARS_ERROR: Syntax error detected (invalid table lookup or terminal mismatch).
; ------------------------------------------------------------------------------
PARS_ERROR:
            XRA A
            STA PARSE_OK        ; 00H = REJECTED

            LDA LD_TYPE
            STA ERR_TOK         ; Offending token type
            LDA LD_LINE
            STA ERR_LINE        ; Offending line number

            LHLD PARSE_PTR
            DCX H
            DCX H               ; Point back to offending token record
            SHLD ERR_ADDR
            HLT

; ==============================================================================
;                     TABLE-DRIVEN PARSER SUBROUTINES
; ==============================================================================

; ------------------------------------------------------------------------------
; TABLE_LOOKUP: Look up rule number in 2D Parse Table M[X, lookahead].
;   Input : Top-of-stack nonterminal X in A (10H..1CH)
;           Lookahead token in LD_TYPE (00H..0DH)
;   Output: Rule # in Accumulator A (01H..18H = 1..24), or 00H on error.
;   Computation:
;     Row = X - 10H (0..12)
;     Offset = (Row << 4) | (LD_TYPE & 0FH)
;     Rule = PARSE_TABLE[Offset]
; ------------------------------------------------------------------------------
TABLE_LOOKUP:
            PUSH B
            PUSH D
            PUSH H

            SUI 10H             ; Row = X - 10H (0..12)
            ; Shift left 4 positions (Row * 16)
            RLC
            RLC
            RLC
            RLC
            ANI 0F0H
            MOV C, A            ; C = Row * 16

            LDA LD_TYPE         ; Column = LD_TYPE (0..13)
            CPI 0EH             ; >= 14 is outside valid terminal range
            JNC TBL_ERR_RET

            ORA C               ; A = (Row * 16) | Column
            MOV E, A
            MVI D, 00H          ; DE = Offset

            LXI H, PARSE_TABLE
            DAD D               ; HL = PARSE_TABLE + Offset
            MOV A, M            ; A = Rule # from matrix
            JMP TBL_EXIT

TBL_ERR_RET:
            XRA A               ; 00H = Error

TBL_EXIT:
            POP H
            POP D
            POP B
            RET

; ------------------------------------------------------------------------------
; PUSH_RULE_RHS: Pushes production RHS symbols in reverse order.
;   Input: Rule # in A (1..24)
;   Uses RULE_TABLE records (4 bytes each: [Length, Sym1, Sym2, Sym3]).
; ------------------------------------------------------------------------------
PUSH_RULE_RHS:
            PUSH B
            PUSH D
            PUSH H

            ; Offset = (Rule - 1) * 4
            DCR A               ; 0..23
            ADD A               ; * 2
            ADD A               ; * 4
            MOV E, A
            MVI D, 00H

            LXI H, RULE_TABLE
            DAD D               ; HL points to [Length, Sym1, Sym2, Sym3]

            MOV C, M            ; C = Length of RHS (0..3)
            MOV A, C
            ORA A
            JZ PUSH_RHS_EXIT    ; Length 0 = epsilon production (push nothing)

PUSH_RHS_LOOP:
            INX H
            MOV A, M            ; Load symbol to push
            CALL PUSH_STACK
            DCR C
            JNZ PUSH_RHS_LOOP

PUSH_RHS_EXIT:
            POP H
            POP D
            POP B
            RET

; ------------------------------------------------------------------------------
; PUSH_STACK: Pushes byte in Accumulator A onto pushdown grammar stack.
;   Tracks DEPTH (7F23H) and MAX_DEPTH (7F24H).
; ------------------------------------------------------------------------------
PUSH_STACK:
            PUSH H
            PUSH B
            MOV B, A            ; Save symbol to push

            LHLD STK_PTR
            MOV M, B            ; Write symbol at [STK_PTR]
            INX H
            SHLD STK_PTR

            ; Depth = STK_PTR - STACK_BASE (Low byte L since base is 3900H)
            MOV A, L
            STA DEPTH
            LDA MAX_DEPTH
            CMP L               ; Compare MAX with current depth
            JNC PUSH_STK_DONE
            MOV A, L
            STA MAX_DEPTH       ; Update peak stack depth

PUSH_STK_DONE:
            POP B
            POP H
            RET

; ------------------------------------------------------------------------------
; POP_STACK: Pops byte from pushdown grammar stack into Accumulator A.
; ------------------------------------------------------------------------------
POP_STACK:
            PUSH H
            PUSH B
            LHLD STK_PTR
            DCX H
            MOV B, M            ; B = popped symbol
            SHLD STK_PTR

            ; Update depth
            MOV A, L
            STA DEPTH
            MOV A, B            ; Return popped symbol in A
            POP B
            POP H
            RET

; ------------------------------------------------------------------------------
; PEEK_STACK: Inspects top symbol on grammar stack without popping it.
; ------------------------------------------------------------------------------
PEEK_STACK:
            PUSH H
            LHLD STK_PTR
            DCX H
            MOV A, M            ; Read top symbol
            POP H
            RET

; ------------------------------------------------------------------------------
; LD_TK: Load next lookahead token from 2800H and parallel line from 3000H.
; ------------------------------------------------------------------------------
LD_TK:
            PUSH H
            LHLD PARSE_PTR
            MOV A, M            ; Type byte
            STA LD_TYPE
            INX H
            MOV A, M            ; Value byte
            STA LD_VAL
            INX H
            SHLD PARSE_PTR

            LHLD LINE_PTR
            MOV A, M            ; Line number byte
            STA LD_LINE
            INX H
            SHLD LINE_PTR
            POP H
            RET

; ==============================================================================
;               PRODUCTION RULE DEFINITION TABLE (24 RULES)
;   Each rule is 4 bytes: [Length, Sym1, Sym2, Sym3]
;   Symbols are stored in the order they must be pushed onto the stack
;   so that the first symbol of the production ends up on TOP of the stack.
; ==============================================================================
RULE_TABLE:
            DB 01H, 11H, 00H, 00H ; Rule 01: NT_PROGRAM -> NT_DS_LIST
            DB 02H, 11H, 12H, 00H ; Rule 02: NT_DS_LIST -> NT_DS NT_DS_LIST
            DB 00H, 00H, 00H, 00H ; Rule 03: NT_DS_LIST -> ε
            DB 02H, 09H, 13H, 00H ; Rule 04: NT_DS -> NT_DECL ;
            DB 02H, 09H, 15H, 00H ; Rule 05: NT_DS -> NT_STMT ;
            DB 03H, 14H, 02H, 01H ; Rule 06: NT_DECL -> int IDENT opt_init
            DB 02H, 16H, 08H, 00H ; Rule 07: NT_OPT_INIT -> = expr
            DB 00H, 00H, 00H, 00H ; Rule 08: NT_OPT_INIT -> ε
            DB 03H, 16H, 08H, 02H ; Rule 09: NT_STMT -> IDENT = expr
            DB 02H, 17H, 18H, 00H ; Rule 10: NT_EXPR -> simple opt_rel
            DB 02H, 18H, 0AH, 00H ; Rule 11: NT_OPT_REL -> > simple
            DB 02H, 18H, 0BH, 00H ; Rule 12: NT_OPT_REL -> == simple
            DB 00H, 00H, 00H, 00H ; Rule 13: NT_OPT_REL -> ε
            DB 02H, 19H, 1AH, 00H ; Rule 14: NT_SIMPLE -> term simple_tail
            DB 03H, 19H, 1AH, 04H ; Rule 15: NT_SIM_TAIL -> + term simple_tail
            DB 03H, 19H, 1AH, 05H ; Rule 16: NT_SIM_TAIL -> - term simple_tail
            DB 00H, 00H, 00H, 00H ; Rule 17: NT_SIM_TAIL -> ε
            DB 02H, 1BH, 1CH, 00H ; Rule 18: NT_TERM -> factor term_tail
            DB 03H, 1BH, 1CH, 06H ; Rule 19: NT_TRM_TAIL -> * factor term_tail
            DB 03H, 1BH, 1CH, 07H ; Rule 20: NT_TRM_TAIL -> / factor term_tail
            DB 00H, 00H, 00H, 00H ; Rule 21: NT_TRM_TAIL -> ε
            DB 01H, 02H, 00H, 00H ; Rule 22: NT_FACTOR -> IDENT
            DB 01H, 03H, 00H, 00H ; Rule 23: NT_FACTOR -> NUMBER
            DB 03H, 0DH, 16H, 0CH ; Rule 24: NT_FACTOR -> ( expr )

; ==============================================================================
;                       LEXICAL SCANNER ENGINE (PHASE A)
; ==============================================================================

GET_NEXT_TOKEN:
            PUSH H
            PUSH D
            PUSH B

            LHLD SRC_PTR

SKIP_WHITESPACE:
            MOV A, M
            ORA A
            JZ SCAN_EOF
            CPI 24H             ; '$'
            JZ SCAN_EOF
            CPI 20H             ; ' '
            JZ ADV_CHAR
            CPI 09H             ; '\t'
            JZ ADV_CHAR
            CPI 0DH             ; '\r'
            JZ ADV_CHAR
            CPI 0AH             ; '\n'
            JNZ CHK_COMM
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP ADV_CHAR

CHK_COMM:
            CPI 23H             ; '#'
            JZ SKIP_COMM
            CPI 2FH             ; '/'
            JNZ DISPATCH_TOK

            INX H
            MOV A, M
            DCX H
            CPI 2FH             ; '//'
            JNZ DISPATCH_TOK

SKIP_COMM:
            MOV A, M
            ORA A
            JZ SCAN_EOF
            CPI 0AH
            JZ COMM_END
            INX H
            JMP SKIP_COMM

COMM_END:
            INX H
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP SKIP_WHITESPACE

ADV_CHAR:
            INX H
            JMP SKIP_WHITESPACE

DISPATCH_TOK:
            MOV A, M
            ORA A
            JZ SCAN_EOF
            CPI 24H
            JZ SCAN_EOF

            CALL IS_LETTER
            JC SCAN_ID
            CALL IS_DIGIT
            JC SCAN_NUM

            CPI 2BH             ; '+'
            JZ TOK_P
            CPI 2DH             ; '-'
            JZ TOK_M
            CPI 2AH             ; '*'
            JZ TOK_S
            CPI 2FH             ; '/'
            JZ TOK_D
            CPI 3DH             ; '='
            JZ TOK_EQ
            CPI 3EH             ; '>'
            JZ TOK_G
            CPI 3BH             ; ';'
            JZ TOK_SM
            CPI 28H             ; '('
            JZ TOK_LP
            CPI 29H             ; ')'
            JZ TOK_RP

            ; Unknown char: advance past it
            INX H
            JMP SKIP_WHITESPACE

TOK_P:      MVI A, TOK_PLUS
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_M:      MVI A, TOK_MINUS
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_S:      MVI A, TOK_STAR
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_D:      MVI A, TOK_SLASH
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_EQ:     INX H
            MOV A, M
            DCX H
            CPI 3DH             ; '=='
            JZ TOK_EE

            MVI A, TOK_EQUAL
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_EE:     MVI A, TOK_EQEQ
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            INX H
            JMP SCAN_OUT

TOK_G:      MVI A, TOK_GT
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_LP:     MVI A, TOK_LPAREN
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_RP:     MVI A, TOK_RPAREN
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

TOK_SM:     MVI A, TOK_SEMI
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_OUT

SCAN_EOF:   MVI A, TOK_EOF
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            JMP SCAN_OUT

SCAN_ID:    LXI D, CUR_NAME
            MVI C, 08H
            MOV A, M
            STA CUR_VAL

ID_LOOP:    MOV A, M
            CALL IS_LETTER
            JC ID_STORE
            CALL IS_DIGIT
            JC ID_STORE
            JMP ID_DONE

ID_STORE:   STAX D
            INX H
            INX D
            DCR C
            JNZ ID_LOOP

ID_SKIP:    MOV A, M
            CALL IS_LETTER
            JC ID_SKP_ADV
            CALL IS_DIGIT
            JC ID_SKP_ADV
            JMP ID_DONE
ID_SKP_ADV: INX H
            JMP ID_SKIP

ID_DONE:    XRA A
            STAX D
            CALL CHECK_KEYWORD_INT
            JZ ID_IS_INT

            MVI A, TOK_IDENT
            STA CUR_TYPE
            JMP SCAN_OUT

ID_IS_INT:  MVI A, TOK_INT
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            JMP SCAN_OUT

SCAN_NUM:   MVI B, 00H
NUM_LOOP:   MOV A, M
            CALL IS_DIGIT
            JNC NUM_DONE

            ; B = B * 10 + digit
            MOV A, B
            ADD A               ; * 2
            MOV C, A
            ADD A               ; * 4
            ADD A               ; * 8
            ADD C               ; * 10
            MOV C, A

            MOV A, M
            SUI 30H             ; ASCII -> binary
            ADD C
            MOV B, A
            INX H
            JMP NUM_LOOP

NUM_DONE:   MOV A, B
            STA CUR_VAL
            MVI A, TOK_NUM
            STA CUR_TYPE
            JMP SCAN_OUT

SCAN_OUT:   SHLD SRC_PTR
            POP B
            POP D
            POP H
            RET

; ------------------------------------------------------------------------------
; HELPER SUBROUTINES: IS_LETTER, IS_DIGIT, CHECK_KEYWORD_INT
; ------------------------------------------------------------------------------
IS_LETTER:
            CPI 5FH             ; '_'
            JZ IS_L_TRUE
            CPI 61H             ; 'a'
            JC CHK_UC
            CPI 7BH             ; 'z'+1
            JC IS_L_TRUE
CHK_UC:     CPI 41H             ; 'A'
            JC IS_L_FALSE
            CPI 5BH             ; 'Z'+1
            JC IS_L_TRUE
IS_L_FALSE: STC
            CMC
            RET
IS_L_TRUE:  STC
            RET

IS_DIGIT:
            CPI 30H             ; '0'
            JC IS_D_FALSE
            CPI 3AH             ; '9'+1
            JC IS_D_TRUE
IS_D_FALSE: STC
            CMC
            RET
IS_D_TRUE:  STC
            RET

CHECK_KEYWORD_INT:
            LXI D, CUR_NAME
            LDAX D
            CPI 69H             ; 'i'
            RNZ
            INX D
            LDAX D
            CPI 6EH             ; 'n'
            RNZ
            INX D
            LDAX D
            CPI 74H             ; 't'
            RNZ
            INX D
            LDAX D
            ORA A               ; '\0'
            RET

; ==============================================================================
;                        END OF TABLE_PARSER.ASM
; ==============================================================================
