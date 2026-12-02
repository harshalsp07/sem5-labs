; ==============================================================================
;                  MINIC SYNTAX PARSER (RECURSIVE DESCENT) FOR 8085
; ==============================================================================
; Description:
;   Phase 2 of the MiniC front-end. An integrated scanner converts the ASCII
;   source stored at 2000H into a 2-byte token stream at 2800H (identical
;   layout to Lexer/lexer.asm), and a recursive-descent parser then walks
;   that token stream and validates it against the extended MiniC grammar.
;
;   Grammar (extended, vs. the reference grammar in Lexer/REPORT.md):
;     program      -> decl_or_stmt*
;     decl_or_stmt -> decl ';' | stmt ';'
;     decl         -> 'int' IDENT ('=' expr)?          ';'
;     stmt         -> IDENT '=' expr                   ';'
;     expr         -> simple ( '>' | '==' ) simple ?   ; NEW: comparison
;     simple       -> term (('+' | '-') term)*
;     term         -> factor (('*' | '/') factor)*
;     factor       -> IDENT | NUMBER | '(' expr ')'    ; NEW: grouping
;   Each nonterminal maps to one PARSE_* subroutine. Recursion (nested
;   parenthesized expressions) is handled naturally by the 8085 call stack.
;
; Memory Layout:
;   2000H - 27FFH : Input MiniC Source Code (ASCII text, null-terminated 00H)
;   2800H - 2FFFH : Token Stream (2 Bytes per Token: [Type, Value]) - same
;                   layout as Lexer/lexer.asm, byte-for-byte compatible
;   3000H - 37FFH : Parallel Line Table (1 byte: line number of token k
;                   stored at 3000H + k; used for error reporting)
;   4000H - 4BFFH : Parser Executable Machine Code (Entry Point: 4000H)
;   7F00H - 7F2FH : Internal Status & State Variables
;   FFFFH (down)  : Call Stack (PARSE_* returns, factor recursion)
;
; Token Record Format in Memory (2800H+):
;     Byte 0 (2800H + 2*k)     : Token Type Code (00H to 0DH)
;     Byte 1 (2800H + 2*k + 1) : Token Value / Attribute
;     Byte    (3000H + k)      : Line number the token was found on
;
; Token Type Codes (base set identical to the lexer, four additions):
;   00H = TOK_EOF    (end of input sentinel)   -> Value: 00H
;   01H = TOK_INT    (keyword 'int')           -> Value: 00H
;   02H = TOK_IDENT  (identifier variable)     -> Value: ASCII of 1st char
;   03H = TOK_NUM    (numeric constant 0-255)  -> Value: binary value
;   04H = TOK_PLUS   ('+')                     -> Value: 00H
;   05H = TOK_MINUS  ('-')                     -> Value: 00H
;   06H = TOK_STAR   ('*')                     -> Value: 00H
;   07H = TOK_SLASH  ('/')                     -> Value: 00H
;   08H = TOK_EQUAL  ('=')                     -> Value: 00H
;   09H = TOK_SEMI   (';')                     -> Value: 00H
;   0AH = TOK_GT     ('>')   NEW (comparison)  -> Value: 00H
;   0BH = TOK_EQEQ   ('==')  NEW (comparison)  -> Value: 00H
;   0CH = TOK_LPAREN ('(')   NEW (grouping)    -> Value: 00H
;   0DH = TOK_RPAREN (')')   NEW (grouping)    -> Value: 00H
;
; Result Flags (inspect these in the simulator after HLT):
;   7F20H PARSE_OK  : 01H = syntax valid, 00H = syntax error found
;   7F21H STMT_CNT  : number of decl/stmt units successfully parsed
;   7F22H NODE_CNT  : grammar units recognized (tokens matched + completed
;                     nonterminals) = node count of the parse tree
;   7F23H DEPTH     : current expression recursion depth (0 when halted)
;   7F24H MAX_DEPTH : peak expression recursion depth (4 + 4 * max depth
;                     of nested parentheses)
;   7F25H PARSE_PTR : token stream read pointer at error time (points to
;                     the record AFTER the offending one; see ERR_ADDR)
;   7F29H ERR_TOK   : type code of the unexpected token (00H if none)
;   7F2AH ERR_LINE  : source line of the unexpected token
;   7F2BH ERR_ADDR  : address of the offending 2-byte token record
;
; Scanner State (7F00H - 7F13H, identical block to Lexer/lexer.asm):
;   7F00H - 7F01H : SRC_PTR  - read pointer into the source code
;   7F02H - 7F03H : TOK_PTR  - write pointer into the token stream
;   7F04H         : TOK_CNT  - token count (excluding EOF sentinel)
;   7F05H         : LINE_NUM - current line number
;   7F06H         : CUR_TYPE - type of the most recently scanned token
;   7F07H         : CUR_VAL  - value / attribute of the current token
;   7F08H - 7F10H : CUR_NAME - temporary identifier buffer (8 chars + NUL)
;   7F12H - 7F13H : LNW_PTR  - write pointer into the parallel line table
; ==============================================================================

; ---------------------------------------------------------------- Memory Bases
SRC_BASE    EQU 2000H    ; source code start address
TOK_BASE    EQU 2800H    ; token stream start address
LINE_TBL    EQU 3000H    ; parallel token line table

; ------------------------------------------------------------- Token Constants
TOK_EOF     EQU 00H      ; end of input
TOK_INT     EQU 01H      ; 'int' keyword
TOK_IDENT   EQU 02H      ; identifier
TOK_NUM     EQU 03H      ; number (0..255)
TOK_PLUS    EQU 04H      ; '+'
TOK_MINUS   EQU 05H      ; '-'
TOK_STAR    EQU 06H      ; '*'
TOK_SLASH   EQU 07H      ; '/'
TOK_EQUAL   EQU 08H      ; '='
TOK_SEMI    EQU 09H      ; ';'
TOK_GT      EQU 0AH      ; '>'   (new)
TOK_EQEQ    EQU 0BH      ; '=='  (new)
TOK_LPAREN  EQU 0CH      ; '('   (new)
TOK_RPAREN  EQU 0DH      ; ')'   (new)

; ------------------------------------------------------------ State Addresses
SRC_PTR     EQU 7F00H    ; 2 bytes: source read pointer
TOK_PTR     EQU 7F02H    ; 2 bytes: token write pointer
TOK_CNT     EQU 7F04H    ; 1 byte:  token count
LINE_NUM    EQU 7F05H    ; 1 byte:  line number
CUR_TYPE    EQU 7F06H    ; 1 byte:  current token type
CUR_VAL     EQU 7F07H    ; 1 byte:  current token value
CUR_NAME    EQU 7F08H    ; 9 bytes: identifier buffer
LNW_PTR     EQU 7F12H    ; 2 bytes: line-table write pointer

PARSE_OK    EQU 7F20H    ; 1 byte:  01H accepted / 00H error
STMT_CNT    EQU 7F21H    ; 1 byte:  statements parsed
NODE_CNT    EQU 7F22H    ; 1 byte:  grammar units recognized
DEPTH       EQU 7F23H    ; 1 byte:  current recursion depth
MAX_DEPTH   EQU 7F24H    ; 1 byte:  peak recursion depth
PARSE_PTR   EQU 7F25H    ; 2 bytes: token stream read pointer
LINE_PTR    EQU 7F27H    ; 2 bytes: line table read pointer
ERR_TOK     EQU 7F29H    ; 1 byte:  offending token type
ERR_LINE    EQU 7F2AH    ; 1 byte:  offending token line
ERR_ADDR    EQU 7F2BH    ; 2 bytes: address of offending record
LD_TYPE     EQU 7F2DH    ; 1 byte:  lookahead token type
LD_VAL      EQU 7F2EH    ; 1 byte:  lookahead token value
LD_LINE     EQU 7F2FH    ; 1 byte:  lookahead token line

; ------------------------------------------------------------------------------
;                       EMBEDDED DEFAULT SOURCE PROGRAM
;   ("sample1.mc" + null terminator). Replace these bytes (or edit the
;   memory view directly) to parse another program.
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
;                             MAIN ENTRY POINT (4000H)
; ==============================================================================
            ORG 4000H

START:
            ; 1. Initialize Stack Pointer to top of memory
            LXI SP, 0FFFFH

            ; 2. Scanner state: source read pointer, token write pointer,
            ;    parallel line-table write pointer
            LXI H, SRC_BASE
            SHLD SRC_PTR
            LXI H, TOK_BASE
            SHLD TOK_PTR
            LXI H, LINE_TBL
            SHLD LNW_PTR

            ; 3. Clear counters and result flags
            XRA A
            STA TOK_CNT
            STA LINE_NUM
            STA NODE_CNT
            STA STMT_CNT
            STA DEPTH
            STA MAX_DEPTH
            STA PARSE_OK
            STA ERR_TOK

            ; 4. Line counter starts at 1
            MVI A, 01H
            STA LINE_NUM

; ------------------------------------------------------------------------------
; PHASE A - SCANNING LOOP
; Calls GET_NEXT_TOKEN until TOK_EOF and appends every decoded token to
; the token stream (2800H+) and its line number to the line table (3000H+).
; ------------------------------------------------------------------------------
TOKEN_LOOP:
            CALL GET_NEXT_TOKEN

            ; Append (Type, Value) record at TOK_PTR
            LHLD TOK_PTR
            LDA CUR_TYPE
            MOV M, A
            INX H
            LDA CUR_VAL
            MOV M, A
            INX H
            SHLD TOK_PTR

            ; Append line number at LNW_PTR
            LHLD LNW_PTR
            LDA LINE_NUM
            MOV M, A
            INX H
            SHLD LNW_PTR

            ; Stop when the EOF sentinel was emitted
            LDA CUR_TYPE
            CPI TOK_EOF
            JZ SCAN_DONE

            ; Bump token count (EOF sentinel excluded)
            LDA TOK_CNT
            INR A
            STA TOK_CNT
            JMP TOKEN_LOOP

; ------------------------------------------------------------------------------
; PHASE B - RECURSIVE-DESCENT PARSING
; Walks the token stream left to right, keeping a lookahead in LD_TYPE /
; LD_VAL / LD_LINE. PARSE_PG returns only when the whole token stream was
; consumed by a valid derivation of the grammar.
; ------------------------------------------------------------------------------
SCAN_DONE:
            LXI H, TOK_BASE
            SHLD PARSE_PTR
            LXI H, LINE_TBL
            SHLD LINE_PTR

            CALL LD_TK          ; preload first lookahead token
            CALL PARSE_PG       ; program -> decl_or_stmt*

            MVI A, 01H          ; whole stream consumed: syntax accepted
            STA PARSE_OK

PARS_HALT:
            HLT                 ; inspect 7F20H+ (flags) and 2800H (tokens)

; ==============================================================================
;                          PARSER SUBROUTINE GROUP
; ==============================================================================

; ------------------------------------------------------------------------------
; LD_TK: Load next lookahead token.
;   Reads the 2-byte record at [PARSE_PTR] into LD_TYPE / LD_VAL and the
;   parallel line byte at [LINE_PTR] into LD_LINE, then advances both
;   pointers. Called once per token consumption.
; ------------------------------------------------------------------------------
LD_TK:
            LHLD PARSE_PTR      ; HL = address of next token record
            MOV A, M            ; A = type byte
            STA LD_TYPE
            INX H
            MOV A, M            ; A = value byte
            STA LD_VAL
            INX H
            SHLD PARSE_PTR      ; consume the record

            LHLD LINE_PTR       ; line byte of that same token
            MOV A, M
            STA LD_LINE
            INX H
            SHLD LINE_PTR
            RET

; ------------------------------------------------------------------------------
; MATCH: consume the current lookahead if it has the expected type.
;   Input : B  = expected token type code
;   Effect: on match, loads the next lookahead and counts one token leaf.
;           on mismatch -> PARS_ERROR (parse fails, no backtracking).
; ------------------------------------------------------------------------------
MATCH:
            LDA LD_TYPE
            CMP B
            JZ MATCH_OK

            JMP PARS_ERROR      ; unexpected token: fail fast

MATCH_OK:
            CALL LD_TK          ; advance to the token after the match
            CALL NT_OK          ; count one matched token leaf
            RET

; ------------------------------------------------------------------------------
; PARSE_PG: program -> decl_or_stmt*
;   Dispatches one unit at a time until the lookahead is TOK_EOF.
; ------------------------------------------------------------------------------
PARSE_PG:
            LDA LD_TYPE
            CPI TOK_EOF
            JZ PG_DONE

            CALL PARSE_DS       ; one decl_or_stmt unit
            LDA STMT_CNT
            INR A
            STA STMT_CNT
            JMP PARSE_PG

PG_DONE:
            RET

; ------------------------------------------------------------------------------
; PARSE_DS: decl_or_stmt -> decl ';' | stmt ';'
;   ONE lookahead token decides: 'int' starts a declaration, an
;   identifier starts an assignment statement.
; ------------------------------------------------------------------------------
PARSE_DS:
            LDA LD_TYPE
            CPI TOK_INT
            JZ DS_DECL
            CPI TOK_IDENT
            JZ DS_STMT

            JMP PARS_ERROR      ; neither decl nor stmt

DS_DECL:
            CALL PARSE_DC
            RET
DS_STMT:
            CALL PARSE_ST
            RET

; ------------------------------------------------------------------------------
; PARSE_DC: decl -> 'int' IDENT ('=' expr)? ';'
; ------------------------------------------------------------------------------
PARSE_DC:
            MVI B, TOK_INT      ; 'int'
            CALL MATCH
            MVI B, TOK_IDENT    ; variable name
            CALL MATCH

            LDA LD_TYPE         ; optional initializer?
            CPI TOK_EQUAL
            JZ DC_INIT

DC_SEMI:
            MVI B, TOK_SEMI
            CALL MATCH
            CALL NT_OK          ; count the completed <decl>
            RET

DC_INIT:
            MVI B, TOK_EQUAL
            CALL MATCH
            CALL PARSE_E        ; initializer expression
            JMP DC_SEMI

; ------------------------------------------------------------------------------
; PARSE_ST: stmt -> IDENT '=' expr ';'
; ------------------------------------------------------------------------------
PARSE_ST:
            MVI B, TOK_IDENT    ; target variable
            CALL MATCH
            MVI B, TOK_EQUAL    ; '='
            CALL MATCH
            CALL PARSE_E        ; right-hand expression
            MVI B, TOK_SEMI
            CALL MATCH
            CALL NT_OK          ; count the completed <stmt>
            RET

; ------------------------------------------------------------------------------
; PARSE_E: expr -> simple ( '>' | '==' ) simple ?
;   NEW comparison level; binds loosest, at most one relational operator.
; ------------------------------------------------------------------------------
PARSE_E:
            CALL D_IN
            CALL PARSE_SM       ; left operand (simple)

E_CHK:
            LDA LD_TYPE         ; optional comparison?
            CPI TOK_GT
            JZ E_REL
            CPI TOK_EQEQ
            JZ E_REL
            JMP E_OUT

E_REL:      MOV B, A            ; B = TOK_GT or TOK_EQEQ (A still holds it)
            CALL MATCH
            CALL PARSE_SM       ; right operand (simple)

E_OUT:      CALL D_OUT
            CALL NT_OK          ; count the completed <expr>
            RET

; ------------------------------------------------------------------------------
; PARSE_SM: simple -> term (('+' | '-') term)*
; ------------------------------------------------------------------------------
PARSE_SM:
            CALL D_IN
            CALL PARSE_TM       ; first term

SM_LOOP:
            LDA LD_TYPE
            CPI TOK_PLUS
            JZ SM_OP
            CPI TOK_MINUS
            JZ SM_OP
            JMP SM_OUT

SM_OP:      MOV B, A            ; B = TOK_PLUS or TOK_MINUS
            CALL MATCH
            CALL PARSE_TM       ; next term
            JMP SM_LOOP

SM_OUT:     CALL D_OUT
            CALL NT_OK          ; count the completed <simple>
            RET

; ------------------------------------------------------------------------------
; PARSE_TM: term -> factor (('*' | '/') factor)*
; ------------------------------------------------------------------------------
PARSE_TM:
            CALL D_IN
            CALL PARSE_FC       ; first factor

TM_LOOP:
            LDA LD_TYPE
            CPI TOK_STAR
            JZ TM_OP
            CPI TOK_SLASH
            JZ TM_OP
            JMP TM_OUT

TM_OP:      MOV B, A            ; B = TOK_STAR or TOK_SLASH
            CALL MATCH
            CALL PARSE_FC       ; next factor
            JMP TM_LOOP

TM_OUT:     CALL D_OUT
            CALL NT_OK          ; count the completed <term>
            RET

; ------------------------------------------------------------------------------
; PARSE_FC: factor -> IDENT | NUMBER | '(' expr ')'
;   Parenthesized recursion nests via the 8085 call stack: PARSE_FC calls
;   PARSE_E again, so SP-relative depth tracks nesting level.
; ------------------------------------------------------------------------------
PARSE_FC:
            CALL D_IN
            LDA LD_TYPE
            CPI TOK_NUM
            JZ FC_NUM
            CPI TOK_IDENT
            JZ FC_IDENT
            CPI TOK_LPAREN
            JZ FC_PAREN

            JMP PARS_ERROR      ; expected a factor, found something else

FC_NUM:
            MVI B, TOK_NUM
            CALL MATCH
            JMP FC_OUT
FC_IDENT:
            MVI B, TOK_IDENT
            CALL MATCH
            JMP FC_OUT
FC_PAREN:
            MVI B, TOK_LPAREN
            CALL MATCH
            CALL PARSE_E        ; recursive descent into the group
            MVI B, TOK_RPAREN
            CALL MATCH          ; closing ')'

FC_OUT:     CALL D_OUT
            CALL NT_OK          ; count the completed <factor>
            RET

; ------------------------------------------------------------------------------
; PARS_ERROR: syntax error handler (fail-fast model).
;   Records the offending lookahead and halts. The error context lets the
;   engineer jump straight to the bad token in the simulator's memory view:
;     ERR_TOK  = its type code        ERR_LINE = its source line
;     ERR_ADDR = its token record in the 2800H stream
; ------------------------------------------------------------------------------
PARS_ERROR:
            XRA A
            STA PARSE_OK        ; 00H = syntax rejected

            LDA LD_TYPE
            STA ERR_TOK
            LDA LD_LINE
            STA ERR_LINE

            LHLD PARSE_PTR
            DCX H
            DCX H               ; HL = record of the offending lookahead
            SHLD ERR_ADDR

            JMP PARS_HALT

; ------------------------------------------------------------------------------
; NT_OK: one nonterminal was completed - count it (parse-tree node).
; ------------------------------------------------------------------------------
NT_OK:
            LDA NODE_CNT
            INR A
            STA NODE_CNT
            RET

; ------------------------------------------------------------------------------
; D_IN / D_OUT: expression-recursion depth bookkeeping.
;   Entry increments DEPTH and refreshes MAX_DEPTH; exit decrements DEPTH.
; ------------------------------------------------------------------------------
D_IN:
            PUSH PSW
            LDA DEPTH
            INR A
            STA DEPTH
            MOV C, A            ; C = new depth
            LDA MAX_DEPTH
            CMP C               ; MAX - DEPTH
            JNC D_IN_DONE       ; MAX already >= depth
            MOV A, C
            STA MAX_DEPTH       ; new peak
D_IN_DONE:
            POP PSW
            RET

D_OUT:
            LDA DEPTH
            DCR A
            STA DEPTH
            RET

; ==============================================================================
;                       LEXICAL SCANNING ENGINE (PHASE A)
;   Same structure as Lexer/lexer.asm, extended with the '>' / '==' /
;   '(' / ')' token rules. Produces byte-identical token records for
;   programs that use only the base language.
; ==============================================================================

; ------------------------------------------------------------------------------
; GET_NEXT_TOKEN:
; Reads ASCII characters from [SRC_PTR], skips whitespace & comments,
; classifies lexemes, and sets CUR_TYPE, CUR_VAL, and CUR_NAME.
; ------------------------------------------------------------------------------
GET_NEXT_TOKEN:
            PUSH H
            PUSH D
            PUSH B

            LHLD SRC_PTR        ; HL = current read position in source

; --- Phase 1: Skip Whitespace & Comments ---
SKIP_WHITESPACE:
            MOV A, M            ; Read character at [HL]

            ; Check for EOF / Null terminator (00H) or '$' sentinel
            ORA A
            JZ MATCH_EOF
            CPI 24H             ; '$' sentinel
            JZ MATCH_EOF

            ; Check Spaces, Tabs, and Carriage Returns
            CPI 20H             ; Space (' ')
            JZ ADVANCE_CHAR
            CPI 09H             ; Tab ('\t')
            JZ ADVANCE_CHAR
            CPI 0DH             ; Carriage Return ('\r')
            JZ ADVANCE_CHAR

            ; Check Newline ('\n' = 0AH) -> Increment Line Tracker
            CPI 0AH
            JNZ CHECK_COMMENTS
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP ADVANCE_CHAR

CHECK_COMMENTS:
            ; Check single-line hash comment '#' (23H)
            CPI 23H
            JZ SKIP_HASH_COMMENT

            ; Check single-line slash comment '//' (2FH 2FH)
            CPI 2FH
            JNZ DISPATCH_TOKEN  ; Not '/', proceed to token dispatch

            ; Look ahead at the next character
            INX H
            MOV A, M
            DCX H               ; Restore HL pointer
            CPI 2FH             ; Is the second character also '/'?
            JNZ DISPATCH_TOKEN  ; No -> it is a single '/' division operator

SKIP_HASH_COMMENT:
            ; Skip characters until '\n' or EOF
SKIP_COMMENT_LOOP:
            MOV A, M
            ORA A
            JZ MATCH_EOF
            CPI 0AH             ; Found newline
            JZ COMMENT_END
            INX H
            JMP SKIP_COMMENT_LOOP

COMMENT_END:
            INX H               ; Skip over '\n'
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP SKIP_WHITESPACE

ADVANCE_CHAR:
            INX H               ; Move to next source character
            JMP SKIP_WHITESPACE

; --- Phase 2: Token Classification & Dispatch ---
DISPATCH_TOKEN:
            MOV A, M            ; Reload current character

            ; 1. Check EOF
            ORA A
            JZ MATCH_EOF
            CPI 24H             ; '$'
            JZ MATCH_EOF

            ; 2. Check Identifier / Keyword: Letter or '_'
            CALL IS_LETTER
            JC SCAN_IDENTIFIER

            ; 3. Check Number: Digit ('0'-'9')
            CALL IS_DIGIT
            JC SCAN_NUMBER

            ; 4. Check Operators & Delimiters
            CPI 2BH             ; '+'
            JZ OP_PLUS
            CPI 2DH             ; '-'
            JZ OP_MINUS
            CPI 2AH             ; '*'
            JZ OP_STAR
            CPI 2FH             ; '/'
            JZ OP_SLASH
            CPI 3DH             ; '='  (may become '==')
            JZ OP_EQUAL
            CPI 3EH             ; '>'  (new)
            JZ OP_GT
            CPI 3BH             ; ';'
            JZ OP_SEMI
            CPI 28H             ; '('  (new)
            JZ OP_LPAREN
            CPI 29H             ; ')'  (new)
            JZ OP_RPAREN

            ; Unrecognized character: skip and continue scanning (warns via
            ; the memory view - no token is emitted for it)
            INX H
            JMP SKIP_WHITESPACE

; --- Operator Handlers ---
OP_PLUS:
            MVI A, TOK_PLUS
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_MINUS:
            MVI A, TOK_MINUS
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_STAR:
            MVI A, TOK_STAR
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_SLASH:
            MVI A, TOK_SLASH
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

; '=' with one-character lookahead: '==' is the equality operator.
OP_EQUAL:
            INX H
            MOV A, M            ; peek at the next character
            DCX H               ; restore HL
            CPI 3DH             ; second '='?
            JZ OP_EQEQ

            MVI A, TOK_EQUAL    ; single '=' -> simple assignment
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_EQEQ:
            MVI A, TOK_EQEQ     ; two '=' -> comparison
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            INX H               ; consume both characters
            JMP SCAN_EXIT

OP_GT:
            MVI A, TOK_GT
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_LPAREN:
            MVI A, TOK_LPAREN
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_RPAREN:
            MVI A, TOK_RPAREN
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

OP_SEMI:
            MVI A, TOK_SEMI
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            INX H
            JMP SCAN_EXIT

MATCH_EOF:
            MVI A, TOK_EOF
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            JMP SCAN_EXIT

; --- Phase 3: Identifier & Keyword Scanning ---
SCAN_IDENTIFIER:
            LXI D, CUR_NAME     ; DE = pointer to name buffer (7F08H)
            MVI C, 08H          ; Max identifier length = 8 chars
            MOV A, M
            STA CUR_VAL         ; Store ASCII of 1st char as default attribute

IDENT_LOOP:
            MOV A, M            ; Read current char
            CALL IS_LETTER
            JC IDENT_STORE
            CALL IS_DIGIT
            JC IDENT_STORE
            JMP IDENT_DONE      ; Delimiter found -> end of identifier

IDENT_STORE:
            STAX D              ; Store char in CUR_NAME buffer
            INX H               ; Advance source pointer
            INX D               ; Advance buffer pointer
            DCR C
            JNZ IDENT_LOOP

            ; If identifier length exceeds 8 chars, skip extra characters
IDENT_SKIP_EXTRA:
            MOV A, M
            CALL IS_LETTER
            JC IDENT_SKIP_ADV
            CALL IS_DIGIT
            JC IDENT_SKIP_ADV
            JMP IDENT_DONE
IDENT_SKIP_ADV:
            INX H
            JMP IDENT_SKIP_EXTRA

IDENT_DONE:
            ; Null-terminate the string in CUR_NAME
            XRA A
            STAX D

            ; Check if the scanned identifier is the keyword "int"
            CALL CHECK_KEYWORD_INT
            JZ IS_INT_KEYWORD

            ; Regular variable identifier
            MVI A, TOK_IDENT
            STA CUR_TYPE
            JMP SCAN_EXIT

IS_INT_KEYWORD:
            MVI A, TOK_INT
            STA CUR_TYPE
            XRA A
            STA CUR_VAL         ; Keyword has value 00H
            JMP SCAN_EXIT

; --- Phase 4: Numeric Literal Scanning (Base-10 Accumulation) ---
SCAN_NUMBER:
            MVI B, 00H          ; B = accumulated numeric value (0..255)

NUMBER_LOOP:
            MOV A, M            ; Read character
            CALL IS_DIGIT
            JNC NUMBER_DONE     ; Non-digit -> end of number

            ; Perform B = (B * 10) + digit using binary expansion:
            ; 10 * B = (8 * B) + (2 * B)
            MOV A, B            ; A = B
            ADD A               ; A = 2 * B
            MOV C, A            ; C = 2 * B (save 2*B)
            ADD A               ; A = 4 * B
            ADD A               ; A = 8 * B
            ADD C               ; A = 8*B + 2*B = 10*B
            MOV C, A            ; C = 10 * B

            ; Add new digit value
            MOV A, M            ; Load ASCII digit ('0'-'9')
            SUI 30H             ; Convert ASCII to binary (0-9)
            ADD C               ; A = 10*B + digit
            MOV B, A            ; B = updated accumulated value

            INX H               ; Move to next digit
            JMP NUMBER_LOOP

NUMBER_DONE:
            MOV A, B
            STA CUR_VAL         ; Store 8-bit integer value in CUR_VAL
            MVI A, TOK_NUM
            STA CUR_TYPE
            JMP SCAN_EXIT

; --- Scan Exit Subroutine ---
SCAN_EXIT:
            SHLD SRC_PTR        ; Save updated read pointer
            POP B
            POP D
            POP H
            RET

; ==============================================================================
;                           HELPER SUBROUTINES
; ==============================================================================

; ------------------------------------------------------------------------------
; IS_LETTER:
; Checks if character in Accumulator A is a letter ('a'-'z', 'A'-'Z') or '_' (5FH).
; Output: Carry flag SET (CY=1) if true, CLEAR (CY=0) if false.
; ------------------------------------------------------------------------------
IS_LETTER:
            CPI 5FH             ; '_' (Underscore)
            JZ IS_LET_TRUE

            ; Check lowercase 'a'-'z' (61H - 7AH)
            CPI 61H
            JC CHK_UPPERCASE    ; If < 'a', check uppercase
            CPI 7BH
            JC IS_LET_TRUE      ; If >= 'a' and <= 'z' -> True

CHK_UPPERCASE:
            ; Check uppercase 'A'-'Z' (41H - 5AH)
            CPI 41H
            JC IS_LET_FALSE     ; If < 'A' -> False
            CPI 5BH
            JC IS_LET_TRUE      ; If >= 'A' and <= 'Z' -> True

IS_LET_FALSE:
            STC
            CMC                 ; Clear Carry (CY = 0)
            RET

IS_LET_TRUE:
            STC                 ; Set Carry (CY = 1)
            RET

; ------------------------------------------------------------------------------
; IS_DIGIT:
; Checks if character in Accumulator A is a decimal digit ('0'-'9' = 30H-39H).
; Output: Carry flag SET (CY=1) if true, CLEAR (CY=0) if false.
; ------------------------------------------------------------------------------
IS_DIGIT:
            CPI 30H             ; < '0'
            JC IS_DIG_FALSE
            CPI 3AH             ; <= '9'
            JC IS_DIG_TRUE
IS_DIG_FALSE:
            STC
            CMC                 ; Clear Carry (CY = 0)
            RET
IS_DIG_TRUE:
            STC                 ; Set Carry (CY = 1)
            RET

; ------------------------------------------------------------------------------
; CHECK_KEYWORD_INT:
; Compares string in CUR_NAME buffer against "int\0".
; Output: Zero flag SET (Z=1) if match, CLEAR (Z=0) if mismatch.
; ------------------------------------------------------------------------------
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
            ORA A               ; '\0' (Null terminator)
            RET                 ; Z=1 if null terminator, Z=0 otherwise

; ==============================================================================
;                             END OF PARSER.ASM
; ==============================================================================
