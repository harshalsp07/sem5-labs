; ==============================================================================
;     MINIC BOOTSTRAPPING COMPILER FOR INTEL 8085 (SIM8085 COMPATIBLE)
; ==============================================================================
; Architecture & Bootstrapping Lineage:
;   This single self-contained 8085 assembly file unifies and extends our
;   earlier coursework phases strictly on the Phase-1 Lexer grammar (00H..09H):
;
;     1. Phase A (Reused from Lexer/lexer.asm + parser/parser.asm LINE_TBL):
;        Single-pass DFA scanner reads editable ASCII source at 2000H,
;        emits 2-byte [Type, Val] tokens at 2800H, parallel line numbers at
;        3000H, and full <=8-char identifier strings at 3200H (eliminating
;        first-letter identifier aliasing while keeping 2800H 100% compatible).
;
;     2. Stage-0 Kernel Seed & Relocator (PLANT_RT):
;        Plants a compact bare-metal runtime library (MUL8, DIV8 with div-by-0
;        guard) into CODE_BASE (3A00H), dynamically relocates internal jump
;        targets using RT_RELOC, records runtime entry points (RT_MUL_ADDR,
;        RT_DIV_ADDR), and backpatches the startup JMP CODE_ENTRY header.
;
;     3. Phase B+C (Reused from parser/parser.asm Recursive Descent -> SDT):
;        Adapts PARSE_PG / PARSE_DS / PARSE_DC / PARSE_ST / PARSE_EX / PARSE_TM /
;        PARSE_FC cleanly back to the Phase-1 Lexer grammar and attaches
;        syntax-directed 8085 machine-code emission + Symbol Table (3600H).
;        Catches syntax errors (ERR_KIND=01H), undeclared variables (02H),
;        redeclarations (03H), and buffer overflow (04H) before execution.
;
;     4. Phase D (Native Execution & Console Output Driver):
;        Sets EXEC_MODE=01H, invokes the compiled 8085 binary at CODE_BASE
;        (3A00H) to compute variable values in 3800H+, and formats readable
;        ASCII output ("name = dec (xxH)\n") into OUT_TXT (7000H).
;        Clearing EXEC_MODE=00H before halting also allows setting PC=3A00H
;        directly in Sim8085 to run the compiled target binary standalone.
;
; Baseline Grammar (from Lexer phase):
;   Program    -> DeclOrStmt*
;   DeclOrStmt -> Decl ';' | Stmt ';'
;   Decl       -> 'int' IDENT ('=' Expr)?
;   Stmt       -> IDENT '=' Expr
;   Expr       -> Term (('+' | '-') Term)*
;   Term       -> Factor (('*' | '/') Factor)*
;   Factor     -> IDENT | NUMBER
;
; Memory Map:
;   2000H - 27FFH : MiniC ASCII Source Code (null-terminated, editable text)
;   2800H - 2FFFH : Phase A Token Stream (2 bytes/token: [Type, Val])
;   3000H - 31FFH : Phase A Line Number Table (1 byte/token)
;   3200H - 35FFH : Phase A Identifier Name Table (9 bytes per TOK_IDENT)
;   3600H - 37FFH : Phase C Symbol Table (12 bytes/var: 9B name, 2B addr, 1B flg)
;   3800H - 38FFH : Target Runtime Variable Storage (1 byte per int var)
;   3A00H - 3FFFH : Compiled Native 8085 Binary (Runtime Kernel + User Code)
;   4000H - 4FFFH : Bootstrapped Compiler Code (Entry Point: 4000H)
;   7000H - 73FFH : Formatted ASCII Result Output Buffer
;   7F00H - 7F50H : Telemetry, Lookahead, Symbol, Error & Execution Scoreboard
;   FFFFH (down)  : 8085 Hardware Stack
; ==============================================================================

; ---------------------------------------------------------------- Memory Bases
SRC_BASE    EQU 2000H    ; input MiniC source buffer
TOK_BASE    EQU 2800H    ; 2-byte [Type, Val] token stream
LINE_TBL    EQU 3000H    ; 1-byte line table per token
NAME_TBL    EQU 3200H    ; 9-byte full identifier table per TOK_IDENT
SYM_BASE    EQU 3600H    ; symbol table (12 bytes/entry)
VAR_BASE    EQU 3800H    ; target variable storage
CODE_BASE   EQU 3A00H    ; generated 8085 machine code output
OUT_TXT     EQU 7000H    ; formatted ASCII console output buffer

; ------------------------------------------------------------- Token Constants
TOK_EOF     EQU 00H      ; end of input ('\0' or '$')
TOK_INT     EQU 01H      ; 'int' keyword
TOK_IDENT   EQU 02H      ; variable identifier
TOK_NUM     EQU 03H      ; unsigned integer (0..255)
TOK_PLUS    EQU 04H      ; '+'
TOK_MINUS   EQU 05H      ; '-'
TOK_STAR    EQU 06H      ; '*'
TOK_SLASH   EQU 07H      ; '/'
TOK_EQUAL   EQU 08H      ; '='
TOK_SEMI    EQU 09H      ; ';'
TOK_ERR     EQU 0FEH     ; unrecognized printable character

; ------------------------------------------------------------- Error Codes
ERR_NONE    EQU 00H
ERR_SYNTAX  EQU 01H      ; grammar token mismatch
ERR_UNDEF   EQU 02H      ; use or assignment of undeclared variable
ERR_REDECL  EQU 03H      ; duplicate declaration of variable
ERR_OVFLOW  EQU 04H      ; token / symbol / code buffer overflow

; ---------------------------------------------------- Fixed Kernel Offsets
RT_LEN      EQU 0030H    ; 48 bytes total kernel seed
RT_MUL_OFF  EQU 0003H    ; offset of MUL8 inside kernel
RT_DIV_OFF  EQU 0015H    ; offset of DIV8 inside kernel

; ------------------------------------------------------------ State Variables
; Phase A Scanner State (7F00H - 7F17H, aligned with Lexer & Parser labs)
SRC_PTR     EQU 7F00H    ; 2B: source read pointer
TOK_PTR     EQU 7F02H    ; 2B: token write pointer
TOK_CNT     EQU 7F04H    ; 1B: total tokens (excluding EOF)
LINE_NUM    EQU 7F05H    ; 1B: current source line
CUR_TYPE    EQU 7F06H    ; 1B: scanned token type
CUR_VAL     EQU 7F07H    ; 1B: scanned token value
CUR_NAME    EQU 7F08H    ; 9B: scanned identifier string (7F08H..7F10H)
LNW_PTR     EQU 7F12H    ; 2B: line table write pointer
NAME_WPTR   EQU 7F14H    ; 2B: lexeme name table write pointer
NAME_RPTR   EQU 7F16H    ; 2B: lexeme name table read pointer

; Phase B Parser State (7F20H - 7F2FH, aligned with parser.asm scoreboard)
PARSE_OK    EQU 7F20H    ; 1B: 01H compiled cleanly / 00H error
STMT_CNT    EQU 7F21H    ; 1B: statements & declarations parsed
NODE_CNT    EQU 7F22H    ; 1B: grammar nodes & tokens matched
DEPTH       EQU 7F23H    ; 1B: current expression nesting depth
MAX_DEPTH   EQU 7F24H    ; 1B: peak expression nesting depth
PARSE_PTR   EQU 7F25H    ; 2B: token read pointer
LINE_PTR    EQU 7F27H    ; 2B: line table read pointer
ERR_TOK     EQU 7F29H    ; 1B: offending token type
ERR_LINE    EQU 7F2AH    ; 1B: offending line number
ERR_ADDR    EQU 7F2BH    ; 2B: offending token address in 2800H
LD_TYPE     EQU 7F2DH    ; 1B: lookahead token type
LD_VAL      EQU 7F2EH    ; 1B: lookahead token value
LD_LINE     EQU 7F2FH    ; 1B: lookahead line number

; Phase C/D Compiler, Bootstrapper & Execution Scoreboard (7F30H - 7F50H)
SYM_CNT     EQU 7F30H    ; 1B: declared symbols count
SYM_NPTR    EQU 7F31H    ; 2B: next free slot in symbol table (3600H+)
VAR_NEXT    EQU 7F33H    ; 2B: next free runtime byte in VAR_BASE (3800H+)
OUT_PTR     EQU 7F35H    ; 2B: code emission write cursor (3A00H+)
RT_MUL_ADDR EQU 7F37H    ; 2B: relocated MUL8 address
RT_DIV_ADDR EQU 7F39H    ; 2B: relocated DIV8 address
CODE_ENTRY  EQU 7F3BH    ; 2B: backpatched user code entry address
CODE_LEN    EQU 7F3DH    ; 2B: total emitted machine code length (bytes)
ERR_KIND    EQU 7F3FH    ; 1B: 0=OK, 1=Syntax, 2=Undef, 3=Redecl, 4=Overflow
EXEC_MODE   EQU 7F40H    ; 1B: 1=auto-called by compiler, 0=standalone HLT
EXEC_OK     EQU 7F41H    ; 1B: 1=ran OK, 2=runtime div/0, 0=not run
RUNTIME_ERR EQU 7F42H    ; 1B: 0=OK, 1=divide-by-zero caught
TXT_PTR     EQU 7F43H    ; 2B: ASCII output write cursor (7000H+)
OUT_LEN     EQU 7F45H    ; 2B: ASCII output byte count (excluding NUL)
LD_NAME     EQU 7F47H    ; 9B: full identifier name of lookahead (7F47H..7F4FH)

; ==============================================================================
;                       EMBEDDED MINIC SOURCE PROGRAM (2000H)
;   Edit the DB strings below directly inside Sim8085 and click Assemble -> Run.
; ==============================================================================
            ORG 2000H
SRC_DATA:
            DB '// Sample 1: Reference MiniC Program', 0AH
            DB 'int a;', 0AH
            DB 'int b = 5;', 0AH
            DB 'int c = a * b + 3;', 0AH
            DB 'int d;', 0AH
            DB 'd = c - b * 2;', 0AH
            DB 00H

; ==============================================================================
;                        COMPILER ENTRY POINT (4000H)
; ==============================================================================
            ORG 4000H

START:
            LXI SP, 0FFFFH      ; initialize hardware stack pointer

            ; Initialize pointers and clear scoreboard (7F00H..7F4FH)
            CALL INIT_STATE

            ; ------------------------------------------------------------------
            ; PHASE A: LEXICAL SCANNING (2000H ASCII -> 2800H/3000H/3200H)
            ; ------------------------------------------------------------------
            CALL SCAN_ALL

            ; ------------------------------------------------------------------
            ; STAGE 0 -> STAGE 1: PLANT & RELOCATE RUNTIME KERNEL AT CODE_BASE
            ; ------------------------------------------------------------------
            CALL PLANT_RT

            ; ------------------------------------------------------------------
            ; PHASE B+C: SYNTAX-DIRECTED PARSING & 8085 CODE GENERATION
            ; ------------------------------------------------------------------
            LXI H, TOK_BASE
            SHLD PARSE_PTR
            LXI H, LINE_TBL
            SHLD LINE_PTR
            LXI H, NAME_TBL
            SHLD NAME_RPTR

            CALL LD_TK          ; preload first lookahead token
            CALL PARSE_PG       ; compile program -> 3A00H+

            ; Record compiled binary length = OUT_PTR - CODE_BASE
            LHLD OUT_PTR
            MOV A, L
            SUI 00H             ; L - LOW(CODE_BASE=3A00H)
            MOV E, A
            MOV A, H
            SBI 3AH             ; H - HIGH(CODE_BASE=3A00H)
            MOV D, A
            XCHG
            SHLD CODE_LEN

            MVI A, 01H
            STA PARSE_OK        ; mark compile succeeded

            ; ------------------------------------------------------------------
            ; PHASE D: EXECUTE COMPILED 8085 BINARY & FORMAT ASCII OUTPUT (7000H)
            ; ------------------------------------------------------------------
            MVI A, 01H
            STA EXEC_MODE       ; tell target exit hook to RET back here
            CALL CODE_BASE      ; execute compiled machine code natively!

            XRA A
            STA EXEC_MODE       ; reset so PC=3A00H manual runs stop at HLT

            LDA RUNTIME_ERR
            ORA A
            JNZ RT_ERR_STATE
            MVI A, 01H          ; EXEC_OK = 01H (clean execution)
            JMP SAVE_EXEC_OK
RT_ERR_STATE:
            MVI A, 02H          ; EXEC_OK = 02H (runtime divide-by-zero)
SAVE_EXEC_OK:
            STA EXEC_OK

            CALL FORMAT_OUT     ; format runtime results -> OUT_TXT (7000H)

COMP_HALT:
            HLT                 ; done! Inspect 7000H (ASCII), 3800H (vars), 3A00H (bin)

; ==============================================================================
;                       INITIALIZATION & RUNTIME RELOCATOR
; ==============================================================================

; ------------------------------------------------------------------------------
; INIT_STATE: clears 7F00H..7F4FH and initializes all region pointers.
; ------------------------------------------------------------------------------
INIT_STATE:
            LXI H, 7F00H
            MVI B, 50H          ; clear 80 scoreboard bytes (7F00H..7F4FH)
IS_CLR:
            MVI M, 00H
            INX H
            DCR B
            JNZ IS_CLR

            LXI H, SRC_BASE
            SHLD SRC_PTR
            LXI H, TOK_BASE
            SHLD TOK_PTR
            LXI H, LINE_TBL
            SHLD LNW_PTR
            LXI H, NAME_TBL
            SHLD NAME_WPTR
            SHLD NAME_RPTR
            LXI H, SYM_BASE
            SHLD SYM_NPTR
            LXI H, VAR_BASE
            SHLD VAR_NEXT
            LXI H, CODE_BASE
            SHLD OUT_PTR
            LXI H, OUT_TXT
            SHLD TXT_PTR

            MVI A, 01H
            STA LINE_NUM        ; lines are 1-indexed
            RET

; ------------------------------------------------------------------------------
; PLANT_RT: Stage-0 Runtime Kernel Loader & Relocator.
;   1. Copies 48-byte RT_SEED (JMP header + MUL8 + DIV8) to CODE_BASE.
;   2. Records relocated RT_MUL_ADDR and RT_DIV_ADDR dynamically.
;   3. Backpatches the initial JMP target at CODE_BASE+1 with CODE_ENTRY.
;   4. Relocates every internal jump operand listed in RT_RELOC by +CODE_BASE.
; ------------------------------------------------------------------------------
PLANT_RT:
            ; Copy 48 bytes from RT_SEED into CODE_BASE+
            LXI H, RT_SEED
            MVI B, RT_LEN
PR_COPY:
            MOV A, M
            CALL EMIT_BT
            INX H
            DCR B
            JNZ PR_COPY

            ; Record dynamic entry & helper addresses from OUT_PTR / CODE_BASE
            LHLD OUT_PTR
            SHLD CODE_ENTRY     ; user code starts right after kernel (3A30H)

            ; Backpatch initial JMP target at CODE_BASE+1..2
            XCHG                ; DE = CODE_ENTRY
            LXI H, CODE_BASE
            INX H
            MOV M, E
            INX H
            MOV M, D

            ; RT_MUL_ADDR = CODE_BASE + RT_MUL_OFF (3A03H)
            LXI H, CODE_BASE
            LXI D, RT_MUL_OFF
            DAD D
            SHLD RT_MUL_ADDR

            ; RT_DIV_ADDR = CODE_BASE + RT_DIV_OFF (3A15H)
            LXI H, CODE_BASE
            LXI D, RT_DIV_OFF
            DAD D
            SHLD RT_DIV_ADDR

            ; Relocate all relative 16-bit addresses inside copied kernel
            LXI H, RT_RELOC
PR_REL_LP:
            MOV A, M
            CPI 0FFH
            JZ PR_REL_DN
            MOV E, A
            MVI D, 00H          ; DE = offset of 16-bit target inside kernel
            PUSH H              ; save reloc table cursor
            LXI H, CODE_BASE
            DAD D               ; HL = CODE_BASE + offset
            MOV E, M            ; low byte of relative offset
            INX H
            MOV D, M            ; high byte of relative offset
            PUSH H              ; save slot+1
            XCHG                ; HL = relative target
            LXI B, CODE_BASE
            DAD B               ; HL = CODE_BASE + relative target
            XCHG                ; DE = relocated target address
            POP H               ; HL = slot+1
            MOV M, D            ; patch high byte
            DCX H
            MOV M, E            ; patch low byte
            POP H               ; restore reloc table cursor
            INX H
            JMP PR_REL_LP
PR_REL_DN:
            RET

; ---- Relocatable Bare-Metal Runtime Kernel Seed (48 bytes = 30H) ----
; Internal jumps use offsets relative to 0000H and are relocated at emit time.
RT_SEED:
            ; [00H..02H] Startup jump (backpatched to CODE_ENTRY)
            DB 0C3H, 00H, 00H
            ; [03H..14H] MUL8: A = A * B (unsigned 8-bit; clobbers B, C, D)
            DB 4FH              ; 03H: MOV C, A       (multiplicand)
            DB 78H              ; 04H: MOV A, B       (multiplier)
            DB 0B7H             ; 05H: ORA A          (B == 0?)
            DB 0CAH, 12H, 00H   ; 06H: JZ 0012H       (reloc slot @ 07H)
            DB 57H              ; 09H: MOV D, A       (counter = B)
            DB 3EH, 00H         ; 0AH: MVI A, 00H     (accum = 0)
            DB 81H              ; 0CH: ADD C          (MUL_LP: accum += C)
            DB 15H              ; 0DH: DCR D
            DB 0C2H, 0CH, 00H   ; 0EH: JNZ 000CH      (reloc slot @ 0FH)
            DB 0C9H             ; 11H: RET
            DB 3EH, 00H         ; 12H: MVI A, 00H     (MUL_ZERO)
            DB 0C9H             ; 14H: RET
            ; [15H..2FH] DIV8: A = A / B (unsigned 8-bit; guards B == 0)
            DB 57H              ; 15H: MOV D, A       (save dividend)
            DB 78H              ; 16H: MOV A, B       (divisor)
            DB 0B7H             ; 17H: ORA A          (B == 0?)
            DB 0CAH, 29H, 00H   ; 18H: JZ 0029H       (reloc slot @ 19H)
            DB 7AH              ; 1BH: MOV A, D       (restore dividend)
            DB 0EH, 00H         ; 1CH: MVI C, 00H     (quotient = 0)
            DB 0B8H             ; 1EH: CMP B          (DIV_LP: A < B?)
            DB 0DAH, 27H, 00H   ; 1FH: JC 0027H       (reloc slot @ 20H)
            DB 90H              ; 22H: SUB B          (A -= B)
            DB 0CH              ; 23H: INR C          (quotient++)
            DB 0C3H, 1EH, 00H   ; 24H: JMP 001EH      (reloc slot @ 25H)
            DB 79H              ; 27H: MOV A, C       (DIV_DONE: A = quotient)
            DB 0C9H             ; 28H: RET
            DB 3EH, 01H         ; 29H: MVI A, 01H     (DIV_ZERO)
            DB 32H, 42H, 7FH    ; 2BH: STA RUNTIME_ERR (7F42H)
            DB 0AFH             ; 2EH: XRA A          (return 0)
            DB 0C9H             ; 2FH: RET

; Relocation offset table within RT_SEED (terminated by FFH)
RT_RELOC:   DB 07H, 0FH, 19H, 20H, 25H, 0FFH

; ==============================================================================
;                    PHASE A: LEXICAL SCANNING DRIVER
;   Reused directly from Lexer/lexer.asm + parser/parser.asm LINE_TBL,
;   extended cleanly with NAME_TBL (3200H) for full identifier strings.
; ==============================================================================
SCAN_ALL:
TOKEN_LOOP:
            CALL GET_NEXT_TOKEN

            ; Guard token buffer overflow (max TOK_BASE..2FFFH)
            LHLD TOK_PTR
            MOV A, H
            CPI 30H             ; reached 3000H?
            JNC SEM_OVFLOW

            ; Append [CUR_TYPE, CUR_VAL] record at TOK_PTR (2800H+)
            LDA CUR_TYPE
            MOV M, A
            INX H
            LDA CUR_VAL
            MOV M, A
            INX H
            SHLD TOK_PTR

            ; Append line number at LNW_PTR (3000H+)
            LHLD LNW_PTR
            LDA LINE_NUM
            MOV M, A
            INX H
            SHLD LNW_PTR

            ; If TOK_IDENT, append 9-byte name at NAME_WPTR (3200H+)
            LDA CUR_TYPE
            CPI TOK_IDENT
            JNZ TL_CHK_EOF

            LHLD NAME_WPTR
            MOV A, H
            CPI 36H             ; reached 3600H?
            JNC SEM_OVFLOW
            LXI D, CUR_NAME
            CALL COPY_NAME9
            SHLD NAME_WPTR

TL_CHK_EOF:
            LDA CUR_TYPE
            CPI TOK_EOF
            JZ SCAN_COMPLETE

            LDA TOK_CNT
            INR A
            STA TOK_CNT
            JMP TOKEN_LOOP

SCAN_COMPLETE:
            RET

; ------------------------------------------------------------------------------
; COPY_NAME9: copies 9 bytes from [DE] to [HL], advancing HL by 9.
; ------------------------------------------------------------------------------
COPY_NAME9:
            PUSH B
            MVI C, 09H
CN9_LP:
            LDAX D
            MOV M, A
            INX H
            INX D
            DCR C
            JNZ CN9_LP
            POP B
            RET

; ------------------------------------------------------------------------------
; GET_NEXT_TOKEN: (From Lexer/lexer.asm)
; ------------------------------------------------------------------------------
GET_NEXT_TOKEN:
            PUSH H
            PUSH D
            PUSH B

            LHLD SRC_PTR

SKIP_WHITESPACE:
            MOV A, M
            ORA A
            JZ MATCH_EOF
            CPI 24H             ; '$'
            JZ MATCH_EOF

            CPI 20H             ; ' '
            JZ ADVANCE_CHAR
            CPI 09H             ; '\t'
            JZ ADVANCE_CHAR
            CPI 0DH             ; '\r'
            JZ ADVANCE_CHAR

            CPI 0AH             ; '\n'
            JNZ CHECK_COMMENTS
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP ADVANCE_CHAR

CHECK_COMMENTS:
            CPI 23H             ; '#'
            JZ SKIP_HASH_COMMENT

            CPI 2FH             ; '/'
            JNZ DISPATCH_TOKEN
            INX H
            MOV A, M
            DCX H
            CPI 2FH             ; '//'
            JNZ DISPATCH_TOKEN

SKIP_HASH_COMMENT:
SKIP_COMMENT_LOOP:
            MOV A, M
            ORA A
            JZ MATCH_EOF
            CPI 24H             ; '$'
            JZ MATCH_EOF
            CPI 0AH             ; '\n'
            JZ COMMENT_END
            INX H
            JMP SKIP_COMMENT_LOOP

COMMENT_END:
            INX H
            LDA LINE_NUM
            INR A
            STA LINE_NUM
            JMP SKIP_WHITESPACE

ADVANCE_CHAR:
            INX H
            JMP SKIP_WHITESPACE

DISPATCH_TOKEN:
            MOV A, M
            ORA A
            JZ MATCH_EOF
            CPI 24H
            JZ MATCH_EOF

            CALL IS_LETTER
            JC SCAN_IDENTIFIER

            CALL IS_DIGIT
            JC SCAN_NUMBER

            CPI 2BH             ; '+'
            JZ OP_PLUS
            CPI 2DH             ; '-'
            JZ OP_MINUS
            CPI 2AH             ; '*'
            JZ OP_STAR
            CPI 2FH             ; '/'
            JZ OP_SLASH
            CPI 3DH             ; '='
            JZ OP_EQUAL
            CPI 3BH             ; ';'
            JZ OP_SEMI

            ; Invalid / unrecognized character -> emit TOK_ERR (0FEH)
            STA CUR_VAL
            MVI A, TOK_ERR
            STA CUR_TYPE
            INX H
            JMP SCAN_EXIT

OP_PLUS:
            MVI A, TOK_PLUS
            JMP OP_EMIT0
OP_MINUS:
            MVI A, TOK_MINUS
            JMP OP_EMIT0
OP_STAR:
            MVI A, TOK_STAR
            JMP OP_EMIT0
OP_SLASH:
            MVI A, TOK_SLASH
            JMP OP_EMIT0
OP_EQUAL:
            MVI A, TOK_EQUAL
            JMP OP_EMIT0
OP_SEMI:
            MVI A, TOK_SEMI
OP_EMIT0:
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

SCAN_IDENTIFIER:
            LXI D, CUR_NAME
            MVI C, 08H
            MOV A, M
            STA CUR_VAL         ; preserve 1st char ASCII in [Type, Val]

IDENT_LOOP:
            MOV A, M
            CALL IS_LETTER
            JC IDENT_STORE
            CALL IS_DIGIT
            JC IDENT_STORE
            JMP IDENT_DONE

IDENT_STORE:
            STAX D
            INX H
            INX D
            DCR C
            JNZ IDENT_LOOP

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
            XRA A
            STAX D

            CALL CHECK_KEYWORD_INT
            JZ IS_INT_KEYWORD

            MVI A, TOK_IDENT
            STA CUR_TYPE
            JMP SCAN_EXIT

IS_INT_KEYWORD:
            MVI A, TOK_INT
            STA CUR_TYPE
            XRA A
            STA CUR_VAL
            JMP SCAN_EXIT

SCAN_NUMBER:
            MVI B, 00H

NUMBER_LOOP:
            MOV A, M
            CALL IS_DIGIT
            JNC NUMBER_DONE

            ; B = B * 10 + digit = 8*B + 2*B + (ch - '0')
            MOV A, B
            ADD A               ; 2B
            MOV C, A
            ADD A               ; 4B
            ADD A               ; 8B
            ADD C               ; 10B
            MOV C, A

            MOV A, M
            SUI 30H
            ADD C
            MOV B, A

            INX H
            JMP NUMBER_LOOP

NUMBER_DONE:
            MOV A, B
            STA CUR_VAL
            MVI A, TOK_NUM
            STA CUR_TYPE
            JMP SCAN_EXIT

SCAN_EXIT:
            SHLD SRC_PTR
            POP B
            POP D
            POP H
            RET

; ------------------------------------------------------------------------------
; Character Class & Keyword Helpers (from Lexer/lexer.asm)
; ------------------------------------------------------------------------------
IS_LETTER:
            CPI 5FH             ; '_'
            JZ IS_LET_TRUE
            CPI 61H             ; 'a'
            JC CHK_UPPER
            CPI 7BH             ; 'z'+1
            JC IS_LET_TRUE
CHK_UPPER:
            CPI 41H             ; 'A'
            JC IS_LET_FALSE
            CPI 5BH             ; 'Z'+1
            JC IS_LET_TRUE
IS_LET_FALSE:
            STC
            CMC
            RET
IS_LET_TRUE:
            STC
            RET

IS_DIGIT:
            CPI 30H             ; '0'
            JC IS_DIG_FALSE
            CPI 3AH             ; '9'+1
            JC IS_DIG_TRUE
IS_DIG_FALSE:
            STC
            CMC
            RET
IS_DIG_TRUE:
            STC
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
            ORA A
            RET

; ==============================================================================
;     PHASE B+C: RECURSIVE-DESCENT PARSER & SYNTAX-DIRECTED CODE GENERATOR
;   Reused from parser/parser.asm on baseline grammar (00H..09H).
;   Adds Symbol Table allocation + native 8085 opcode emission into CODE_BASE.
; ==============================================================================

; ------------------------------------------------------------------------------
; LD_TK: loads [LD_TYPE, LD_VAL, LD_LINE] and, for TOK_IDENT, copies full name
;        into LD_NAME (7F47H) while advancing PARSE_PTR / LINE_PTR / NAME_RPTR.
; ------------------------------------------------------------------------------
LD_TK:
            PUSH H
            PUSH D
            PUSH B

            LHLD PARSE_PTR
            MOV A, M
            STA LD_TYPE
            INX H
            MOV A, M
            STA LD_VAL
            INX H
            SHLD PARSE_PTR

            LHLD LINE_PTR
            MOV A, M
            STA LD_LINE
            INX H
            SHLD LINE_PTR

            LDA LD_TYPE
            CPI TOK_IDENT
            JNZ LD_DONE

            LHLD NAME_RPTR      ; source name slot in 3200H+
            XCHG                ; DE = source name
            LXI H, LD_NAME      ; HL = destination buffer (7F47H)
            CALL COPY_NAME9
            XCHG                ; HL = updated source name pointer (+9)
            SHLD NAME_RPTR

LD_DONE:
            POP B
            POP D
            POP H
            RET

; ------------------------------------------------------------------------------
; MATCH: verifies LD_TYPE == B, consumes token, counts node, else PARS_ERROR.
; ------------------------------------------------------------------------------
MATCH:
            LDA LD_TYPE
            CMP B
            JZ MATCH_OK
            JMP PARS_ERROR
MATCH_OK:
            CALL LD_TK
            CALL NT_OK
            RET

; ------------------------------------------------------------------------------
; PARSE_PG: program -> decl_or_stmt*
; ------------------------------------------------------------------------------
PARSE_PG:
            LDA LD_TYPE
            CPI TOK_EOF
            JZ PG_DONE

            CALL PARSE_DS
            LDA STMT_CNT
            INR A
            STA STMT_CNT
            JMP PARSE_PG

PG_DONE:
            ; Emit dual-mode exit hook at end of compiled binary:
            ;   LDA EXEC_MODE (7F40H)  ; 3A 40 7F
            ;   ORA A                  ; B7
            ;   RNZ                    ; C0 (returns to compiler Phase D)
            ;   HLT                    ; 76 (halts if executed standalone at 3A00H)
            MVI A, 3AH
            CALL EMIT_BT
            MVI A, 40H
            CALL EMIT_BT
            MVI A, 7FH
            CALL EMIT_BT
            MVI A, 0B7H
            CALL EMIT_BT
            MVI A, 0C0H
            CALL EMIT_BT
            MVI A, 76H
            CALL EMIT_BT
            RET

; ------------------------------------------------------------------------------
; PARSE_DS: decl_or_stmt -> decl ';' | stmt ';'
; ------------------------------------------------------------------------------
PARSE_DS:
            LDA LD_TYPE
            CPI TOK_INT
            JZ DS_DECL
            CPI TOK_IDENT
            JZ DS_STMT
            JMP PARS_ERROR
DS_DECL:
            CALL PARSE_DC
            RET
DS_STMT:
            CALL PARSE_ST
            RET

; ------------------------------------------------------------------------------
; PARSE_DC: decl -> 'int' IDENT ('=' expr)? ';'
;   Checks redeclaration before consuming IDENT, allocates var addr in 3800H+,
;   and emits either initializer expression or deterministic zero-init (XRA A).
; ------------------------------------------------------------------------------
PARSE_DC:
            MVI B, TOK_INT
            CALL MATCH

            LDA LD_TYPE
            CPI TOK_IDENT
            JNZ PARS_ERROR

            ; Reject duplicate declaration of existing identifier
            CALL SYM_LK
            JC SEM_REDECL

            CALL SYM_ADD        ; DE = newly allocated variable address
            PUSH D

            MVI B, TOK_IDENT
            CALL MATCH

            LDA LD_TYPE
            CPI TOK_EQUAL
            JZ DC_INIT

            ; No initializer: emit deterministic XRA A; STA addr
            MVI A, 0AFH         ; XRA A
            CALL EMIT_BT
            POP D
            CALL EMIT_STA_DE
            JMP DC_SEMI

DC_INIT:
            MVI B, TOK_EQUAL
            CALL MATCH
            CALL PARSE_EX       ; leaves expression value in A
            POP D
            CALL EMIT_STA_DE

DC_SEMI:
            MVI B, TOK_SEMI
            CALL MATCH
            CALL NT_OK
            RET

; ------------------------------------------------------------------------------
; PARSE_ST: stmt -> IDENT '=' expr ';'
;   Validates variable is declared before consuming LHS IDENT.
; ------------------------------------------------------------------------------
PARSE_ST:
            LDA LD_TYPE
            CPI TOK_IDENT
            JNZ PARS_ERROR

            CALL SYM_LK
            JNC SEM_UNDEF
            PUSH D              ; save target variable address

            MVI B, TOK_IDENT
            CALL MATCH
            MVI B, TOK_EQUAL
            CALL MATCH
            CALL PARSE_EX       ; code leaving value in A
            POP D
            CALL EMIT_STA_DE

            MVI B, TOK_SEMI
            CALL MATCH
            CALL NT_OK
            RET

; ------------------------------------------------------------------------------
; PARSE_EX: expr -> term (('+' | '-') term)*
;   Preserves exact left-associativity and precedence via stack machine:
;     <left> -> PUSH PSW -> <right> -> MOV B,A -> POP PSW -> ADD B / SUB B
; ------------------------------------------------------------------------------
PARSE_EX:
            CALL D_IN
            CALL PARSE_TM

EX_LOOP:
            LDA LD_TYPE
            CPI TOK_PLUS
            JZ EX_ADD
            CPI TOK_MINUS
            JZ EX_SUB
            JMP EX_OUT

EX_ADD:
            MVI A, 0F5H         ; PUSH PSW
            CALL EMIT_BT
            MVI B, TOK_PLUS
            CALL MATCH
            CALL PARSE_TM
            MVI A, 47H          ; MOV B, A
            CALL EMIT_BT
            MVI A, 0F1H         ; POP PSW
            CALL EMIT_BT
            MVI A, 80H          ; ADD B
            CALL EMIT_BT
            JMP EX_LOOP

EX_SUB:
            MVI A, 0F5H         ; PUSH PSW
            CALL EMIT_BT
            MVI B, TOK_MINUS
            CALL MATCH
            CALL PARSE_TM
            MVI A, 47H          ; MOV B, A
            CALL EMIT_BT
            MVI A, 0F1H         ; POP PSW
            CALL EMIT_BT
            MVI A, 90H          ; SUB B
            CALL EMIT_BT
            JMP EX_LOOP

EX_OUT:
            CALL D_OUT
            CALL NT_OK
            RET

; ------------------------------------------------------------------------------
; PARSE_TM: term -> factor (('*' | '/') factor)*
;   Calls dynamically relocated RT_MUL_ADDR / RT_DIV_ADDR in generated binary.
; ------------------------------------------------------------------------------
PARSE_TM:
            CALL D_IN
            CALL PARSE_FC

TM_LOOP:
            LDA LD_TYPE
            CPI TOK_STAR
            JZ TM_MUL
            CPI TOK_SLASH
            JZ TM_DIV
            JMP TM_OUT

TM_MUL:
            MVI A, 0F5H         ; PUSH PSW
            CALL EMIT_BT
            MVI B, TOK_STAR
            CALL MATCH
            CALL PARSE_FC
            MVI A, 47H          ; MOV B, A
            CALL EMIT_BT
            MVI A, 0F1H         ; POP PSW
            CALL EMIT_BT
            MVI A, 0CDH         ; CALL
            CALL EMIT_BT
            LHLD RT_MUL_ADDR
            XCHG
            CALL EMIT_DE
            JMP TM_LOOP

TM_DIV:
            MVI A, 0F5H         ; PUSH PSW
            CALL EMIT_BT
            MVI B, TOK_SLASH
            CALL MATCH
            CALL PARSE_FC
            MVI A, 47H          ; MOV B, A
            CALL EMIT_BT
            MVI A, 0F1H         ; POP PSW
            CALL EMIT_BT
            MVI A, 0CDH         ; CALL
            CALL EMIT_BT
            LHLD RT_DIV_ADDR
            XCHG
            CALL EMIT_DE
            JMP TM_LOOP

TM_OUT:
            CALL D_OUT
            CALL NT_OK
            RET

; ------------------------------------------------------------------------------
; PARSE_FC: factor -> IDENT | NUMBER
; ------------------------------------------------------------------------------
PARSE_FC:
            CALL D_IN
            LDA LD_TYPE
            CPI TOK_NUM
            JZ FC_NUM
            CPI TOK_IDENT
            JZ FC_IDENT
            JMP PARS_ERROR

FC_NUM:
            MVI A, 3EH          ; MVI A, val
            CALL EMIT_BT
            LDA LD_VAL
            CALL EMIT_BT
            MVI B, TOK_NUM
            CALL MATCH
            JMP FC_OUT

FC_IDENT:
            CALL SYM_LK
            JNC SEM_UNDEF
            MVI A, 3AH          ; LDA addr
            CALL EMIT_BT
            CALL EMIT_DE
            MVI B, TOK_IDENT
            CALL MATCH

FC_OUT:
            CALL D_OUT
            CALL NT_OK
            RET

; ==============================================================================
;                       BOOKKEEPING & ERROR HANDLERS
; ==============================================================================
PARS_ERROR:
            MVI A, ERR_SYNTAX
            JMP ERR_COMMON

SEM_UNDEF:
            MVI A, ERR_UNDEF
            JMP ERR_COMMON

SEM_REDECL:
            MVI A, ERR_REDECL
            JMP ERR_COMMON

SEM_OVFLOW:
            MVI A, ERR_OVFLOW

ERR_COMMON:
            STA ERR_KIND
            XRA A
            STA PARSE_OK
            STA EXEC_OK

            LDA LD_TYPE
            STA ERR_TOK
            LDA LD_LINE
            STA ERR_LINE

            LHLD PARSE_PTR
            MOV A, H
            ORA L
            JZ ERR_FORMAT
            DCX H
            DCX H
            SHLD ERR_ADDR

ERR_FORMAT:
            ; Write compact ASCII diagnostic "ERR k L:n\0" to OUT_TXT (7000H)
            LXI H, OUT_TXT
            SHLD TXT_PTR
            MVI A, 45H          ; 'E'
            CALL PUT_CH
            MVI A, 52H          ; 'R'
            CALL PUT_CH
            MVI A, 52H          ; 'R'
            CALL PUT_CH
            MVI A, 20H          ; ' '
            CALL PUT_CH
            LDA ERR_KIND
            ADI 30H
            CALL PUT_CH
            MVI A, 20H          ; ' '
            CALL PUT_CH
            MVI A, 4CH          ; 'L'
            CALL PUT_CH
            MVI A, 3AH          ; ':'
            CALL PUT_CH
            LDA ERR_LINE
            CALL PUT_DEC8
            CALL FO_END
            JMP COMP_HALT

NT_OK:
            LDA NODE_CNT
            INR A
            STA NODE_CNT
            RET

D_IN:
            PUSH PSW
            LDA DEPTH
            INR A
            STA DEPTH
            MOV C, A
            LDA MAX_DEPTH
            CMP C
            JNC D_IN_DONE
            MOV A, C
            STA MAX_DEPTH
D_IN_DONE:
            POP PSW
            RET

D_OUT:
            LDA DEPTH
            DCR A
            STA DEPTH
            RET

; ==============================================================================
;                         SYMBOL TABLE & CODE EMITTERS
; ==============================================================================

; ------------------------------------------------------------------------------
; SYM_LK: searches SYM_BASE for null-terminated LD_NAME (7F47H).
;   Output: CY=1 and DE = variable address if found; CY=0 if not found.
; ------------------------------------------------------------------------------
SYM_LK:
            PUSH H
            PUSH B

            LDA SYM_CNT
            ORA A
            JZ SL_NF
            MOV B, A
            LXI H, SYM_BASE

SL_LP:
            PUSH H
            PUSH B
            CALL STR_CM_LD
            POP B
            POP H
            JZ SL_FD

            LXI D, 000CH         ; 12 bytes per symbol entry
            DAD D
            DCR B
            JNZ SL_LP

SL_NF:
            POP B
            POP H
            STC
            CMC
            RET

SL_FD:
            LXI D, 0009H         ; offset 9 = runtime addr low, high
            DAD D
            MOV E, M
            INX H
            MOV D, M
            STC
            POP B
            POP H
            RET

; ------------------------------------------------------------------------------
; SYM_ADD: inserts LD_NAME into SYM_TAB and allocates 1 byte in VAR_BASE.
;   Output: DE = allocated variable address (3800H+).
; ------------------------------------------------------------------------------
SYM_ADD:
            PUSH H
            PUSH B

            ; Max 42 entries (42 * 12 = 504 bytes inside 3600H..37FFH)
            LDA SYM_CNT
            CPI 2AH
            JNC SEM_OVFLOW

            LHLD SYM_NPTR
            LXI D, LD_NAME
            CALL COPY_NAME9     ; copies 9 bytes, HL now at offset +9

            PUSH H
            LHLD VAR_NEXT
            XCHG                ; DE = allocated var address
            LXI H, 0001H
            DAD D
            SHLD VAR_NEXT
            POP H

            MOV M, E
            INX H
            MOV M, D
            INX H
            MVI M, 01H          ; declared flag = 1
            INX H
            SHLD SYM_NPTR

            LDA SYM_CNT
            INR A
            STA SYM_CNT

            POP B
            POP H
            RET

; Compares null-terminated string at [HL] with LD_NAME (7F47H) -> Z=1 if equal
STR_CM_LD:
            LXI D, LD_NAME
SCL_LP:
            LDAX D
            CMP M
            RNZ
            ORA A
            RZ
            INX H
            INX D
            JMP SCL_LP

; Emits byte in A to [OUT_PTR]; guards upper code bound (< 4000H)
EMIT_BT:
            PUSH H
            PUSH PSW
            LHLD OUT_PTR
            MOV A, H
            CPI 40H             ; collided with compiler @ 4000H?
            JNC SEM_OVFLOW_POP
            POP PSW
            MOV M, A
            INX H
            SHLD OUT_PTR
            POP H
            RET

SEM_OVFLOW_POP:
            POP PSW
            POP H
            JMP SEM_OVFLOW

EMIT_STA_DE:
            MVI A, 32H          ; STA addr opcode
            CALL EMIT_BT
EMIT_DE:
            MOV A, E
            CALL EMIT_BT
            MOV A, D
            CALL EMIT_BT
            RET

; ==============================================================================
;              PHASE D: BARE-METAL CONSOLE OUTPUT FORMATTER (7000H)
;   Walks Symbol Table (3600H) and Variable Memory (3800H+) to format:
;     name = decimal (xxH)\n
;   into OUT_TXT (7000H), terminated with NUL (00H).
; ==============================================================================
FORMAT_OUT:
            LXI H, OUT_TXT
            SHLD TXT_PTR

            ; If runtime div-by-zero happened, emit brief prefix line
            LDA RUNTIME_ERR
            ORA A
            JZ FO_VARS
            MVI A, 5BH          ; '['
            CALL PUT_CH
            MVI A, 44H          ; 'D'
            CALL PUT_CH
            MVI A, 49H          ; 'I'
            CALL PUT_CH
            MVI A, 56H          ; 'V'
            CALL PUT_CH
            MVI A, 2FH          ; '/'
            CALL PUT_CH
            MVI A, 30H          ; '0'
            CALL PUT_CH
            MVI A, 5DH          ; ']'
            CALL PUT_CH
            MVI A, 0AH          ; '\n'
            CALL PUT_CH

FO_VARS:
            LDA SYM_CNT
            ORA A
            JZ FO_END
            MOV B, A
            LXI H, SYM_BASE

FO_LOOP:
            PUSH H              ; save entry base
            PUSH B              ; save remaining symbol count

            ; Emit variable name characters up to '\0'
FO_NAME:
            MOV A, M
            ORA A
            JZ FO_EQ
            CALL PUT_CH
            INX H
            JMP FO_NAME

FO_EQ:
            MVI A, 20H          ; ' '
            CALL PUT_CH
            MVI A, 3DH          ; '='
            CALL PUT_CH
            MVI A, 20H          ; ' '
            CALL PUT_CH

            ; Fetch runtime address at entry offset +9..10
            POP B
            POP H
            PUSH H
            PUSH B
            LXI D, 0009H
            DAD D
            MOV E, M
            INX H
            MOV D, M
            LDAX D              ; A = computed 8-bit variable value

            PUSH PSW            ; keep value for hex display
            CALL PUT_DEC8       ; emit decimal digits

            MVI A, 20H          ; ' '
            CALL PUT_CH
            MVI A, 28H          ; '('
            CALL PUT_CH
            POP PSW             ; restore value
            CALL PUT_HEX8       ; emit 2-digit uppercase hex
            MVI A, 48H          ; 'H'
            CALL PUT_CH
            MVI A, 29H          ; ')'
            CALL PUT_CH
            MVI A, 0AH          ; '\n'
            CALL PUT_CH

            POP B
            POP H
            LXI D, 000CH         ; next symbol entry (+12)
            DAD D
            DCR B
            JNZ FO_LOOP

FO_END:
            ; Terminate output string with NUL
            LHLD TXT_PTR
            MVI M, 00H
            ; Compute OUT_LEN = TXT_PTR - OUT_TXT
FINALIZE_OUT:
            LHLD TXT_PTR
            ; Note: ERR_FORMAT wrote a trailing NUL via PUT_CH, so subtract 1 if NUL
            LXI D, OUT_TXT
            MOV A, L
            SUB E
            MOV L, A
            MOV A, H
            SBB D
            MOV H, A
            SHLD OUT_LEN
            RET

; Append character A into [TXT_PTR], advance TXT_PTR
PUT_CH:
            PUSH H
            LHLD TXT_PTR
            MOV M, A
            INX H
            SHLD TXT_PTR
            POP H
            RET

; Format unsigned byte in A (0..255) as minimal decimal ASCII
PUT_DEC8:
            PUSH B
            PUSH D
            MVI B, 00H          ; hundreds digit
            MVI C, 00H          ; tens digit
PD_100:
            CPI 64H             ; >= 100?
            JC PD_10
            SUI 64H
            INR B
            JMP PD_100
PD_10:
            CPI 0AH             ; >= 10?
            JC PD_UNITS
            SUI 0AH
            INR C
            JMP PD_10
PD_UNITS:
            MOV E, A            ; E = units (0..9)
            MVI D, 00H          ; D = non-zero prefix printed flag

            MOV A, B
            ORA A
            JZ PD_CHK_TEN
            ADI 30H
            CALL PUT_CH
            MVI D, 01H
PD_CHK_TEN:
            MOV A, C
            ORA D               ; print tens if C != 0 or hundreds was printed
            JZ PD_EMIT_UNIT
            MOV A, C
            ADI 30H
            CALL PUT_CH
PD_EMIT_UNIT:
            MOV A, E
            ADI 30H
            CALL PUT_CH
            POP D
            POP B
            RET

; Format byte in A as 2 uppercase hex characters
PUT_HEX8:
            PUSH B
            MOV B, A
            RRC
            RRC
            RRC
            RRC
            ANI 0FH
            CALL NIB_TO_HEX
            CALL PUT_CH
            MOV A, B
            ANI 0FH
            CALL NIB_TO_HEX
            CALL PUT_CH
            POP B
            RET

NIB_TO_HEX:
            CPI 0AH
            JC NTH_DIG
            ADI 37H             ; 'A' - 10 = 41H - 0AH = 37H
            RET
NTH_DIG:
            ADI 30H
            RET

; ==============================================================================
;                    END OF BOOTSTRAP_COMPILER.ASM
; ==============================================================================
