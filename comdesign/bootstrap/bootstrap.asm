; ==============================================================================
;      MINIC+ BOOTSTRAP COMPILER & Q8.8 RUNTIME FOR INTEL 8085 (bootstrap.asm)
; ==============================================================================
; Extends MiniC_Compiler.asm and parser/parser.asm in pure Intel 8085 Assembly:
;   - Preserves base keywords/tokens: int (01H), IDENT (02H), NUM (03H),
;     + - * / = ; (04H..09H), > == ( ) (0AH..0DH)
;   - Adds new language features & keywords:
;       * double (0EH) + floating-point literals (0FH, e.g. 2.5, 3.125)
;         represented in 16-bit signed Q8.8 fixed-point (H = int, L = frac/256)
;       * print(expr); (10H) -> writes formatted ASCII output to 3A00H+!
;       * if (cond) { ... } else { ... } (11H, 12H) with single-pass backpatch
;       * while (cond) { ... } (13H) with loop backpatching
;       * < (17H), { (1FH), } (20H), unary minus '-'
;   - Compiles MiniC+ ASCII at 2000H -> real 8085 machine code at 2800H+!
;   - Also logs scanned tokens at 3C00H+ and typed Symbol Table at 3000H+.
;
; Memory Map (Sim8085):
;   2000H - 27FFH : MiniC+ ASCII Source Code (embedded demo, null-terminated)
;   2800H - 2FFFH : Generated 8085 Machine Code (Q8.8 runtime + compiled code)
;   3000H - 37FFH : Typed Symbol Table (12 bytes/entry: name[9], type[1], addr[2])
;   3800H - 39FFH : Variable Runtime Storage (2 bytes little-endian Q8.8 each)
;   3A00H - 3BFFH : Runtime Output Console Buffer (ASCII text from print(...))
;   3C00H - 3FFFH : Scanned Token Stream (2 bytes/token: [Type, Val])
;   4000H+        : Bootstrap Compiler Executable (Entry: PC = 4000H)
;   7F00H - 7F3FH : Compiler & Runtime State Scoreboard
;   FFFFH (down)  : 8085 Hardware Call / Backpatch Stack
;
; Sim8085 Execution Steps:
;   1. Assemble (PC = 4000H) -> Click Run -> Compiler halts (COMP_OK at 7F1AH=01)
;   2. Set PC = 2800H -> Click Run -> Compiled code executes & halts
;   3. Inspect:
;        - 3A00H (ASCII view): printed output ("19.53\n6\n")
;        - 3800H (Hex view)  : live Q8.8 variable values
;        - 3000H (Hex/ASCII) : typed symbol table (01H=int, 0EH=double)
;        - 3C00H (Hex view)  : scanned 2-byte token stream
; ==============================================================================

; ---------------------------------------------------------------- Memory Bases
SRC_BASE    EQU 2000H
OUT_BASE    EQU 2800H
CODE_STRT   EQU 29D3H    ; Immediately after 467-byte Q8.8 runtime preamble
SYM_BASE    EQU 3000H
VAR_BASE    EQU 3800H
CON_BASE    EQU 3A00H    ; Console ASCII output buffer
TOK_BASE    EQU 3C00H    ; Scanned token stream dump

; ------------------------------------------------------- Runtime Library Entry
RT_SUB16    EQU 2820H
RT_FMUL16   EQU 2825H
RT_FDIV16   EQU 2874H
RT_EQ16     EQU 28F5H
RT_LT16     EQU 2907H
RT_GT16     EQU 2908H
RT_OUT_VAL  EQU 2935H
PRE_LEN     EQU 01D3H    ; 467 bytes

; ------------------------------------------------------- Token Codes (8085)
TOK_EOF     EQU 00H
TOK_INT     EQU 01H
TOK_IDENT   EQU 02H
TOK_NUM     EQU 03H
TOK_PLUS    EQU 04H
TOK_MINUS   EQU 05H
TOK_STAR    EQU 06H
TOK_SLASH   EQU 07H
TOK_EQUAL   EQU 08H
TOK_SEMI    EQU 09H
TOK_GT      EQU 0AH
TOK_EQEQ    EQU 0BH
TOK_LPAREN  EQU 0CH
TOK_RPAREN  EQU 0DH
TOK_DOUBLE  EQU 0EH
TOK_FLOAT   EQU 0FH
TOK_PRINT   EQU 10H
TOK_IF      EQU 11H
TOK_ELSE    EQU 12H
TOK_WHILE   EQU 13H
TOK_LT      EQU 17H
TOK_LBRACE  EQU 1FH
TOK_RBRACE  EQU 20H

; --------------------------------------------------- Compiler State (7F00H+)
SRC_PTR     EQU 7F00H    ; 2B: source read cursor
OUT_PTR     EQU 7F02H    ; 2B: machine code write cursor (2800H+)
TOK_PTR     EQU 7F04H    ; 2B: token stream write cursor (3C00H+)
SYM_NPTR    EQU 7F06H    ; 2B: next free symbol slot (3000H+)
VAR_NEXT    EQU 7F08H    ; 2B: next free variable address (3800H+)
SYM_CNT     EQU 7F0AH    ; 1B: declared variable count
TOK_CNT     EQU 7F0BH    ; 1B: scanned token count
TOK_TYPE    EQU 7F0CH    ; 1B: current token type
TOK_VAL     EQU 7F0DH    ; 1B: current token low-byte value
TOK_Q88     EQU 7F0EH    ; 2B: current numeric Q8.8 value (L=frac, H=int)
TOK_NAME    EQU 7F10H    ; 9B: current identifier buffer (8 chars + NUL)
CUR_TYPE    EQU 7F19H    ; 1B: inferred expr type (01H=int, 0EH=double)
COMP_OK     EQU 7F1AH    ; 1B: 01H = compiled OK, 00H = error
ERR_CODE    EQU 7F1BH    ; 1B: 00H=ok, 01H=syntax, 02H=undeclared, 03H=dup
OUT_LEN     EQU 7F1CH    ; 2B: total emitted machine code bytes
; 7F1EH..7F27H: scratch for lexer fractional conversion & symbol type
FRAC_CNT    EQU 7F1EH    ; 1B
FRAC_VAL    EQU 7F1FH    ; 2B
FRAC_INT    EQU 7F21H    ; 1B
DECL_TY     EQU 7F22H    ; 1B
; 7F30H..7F36H: reserved for generated runtime library at 2800H+

; ==============================================================================
;                 EDITABLE MINIC+ DEMO SOURCE PROGRAM (2000H)
;   Modify any DB '...' line below directly in Sim8085, click Assemble,
;   Run from PC=4000H (compile), then Run from PC=2800H (execute -> 3A00H).
; ==============================================================================
            ORG 2000H
SRC_DATA:
            DB '// MiniC+ Bootstrap', 0AH
            DB 'int n = 3;', 0AH
            DB 'double r = 2.5;', 0AH
            DB 'double pi = 3.125;', 0AH
            DB 'double area = pi * r * r;', 0AH
            DB 'print(area);', 0AH
            DB 'int i = 1;', 0AH
            DB 'int sum = 0;', 0AH
            DB 'while (i < n + 1) {', 0AH
            DB '    sum = sum + i;', 0AH
            DB '    i = i + 1;', 0AH
            DB '}', 0AH
            DB 'if (sum > 5) {', 0AH
            DB '    print(sum);', 0AH
            DB '} else {', 0AH
            DB '    print(0);', 0AH
            DB '}', 0AH, 00H

; ==============================================================================
;                       COMPILER ENTRY POINT (4000H)
; ==============================================================================
            ORG 4000H
START:
            LXI SP, 0FFFFH

            LXI H, SRC_BASE
            SHLD SRC_PTR
            LXI H, OUT_BASE
            SHLD OUT_PTR
            LXI H, TOK_BASE
            SHLD TOK_PTR
            LXI H, SYM_BASE
            SHLD SYM_NPTR
            LXI H, VAR_BASE
            SHLD VAR_NEXT

            XRA A
            STA SYM_CNT
            STA TOK_CNT
            STA TOK_TYPE
            STA COMP_OK
            STA ERR_CODE

            CALL EMIT_PRE
            CALL GET_TK
            CALL PARSE_PG

            ; Emit HLT (76H) at end of compiled user program
            MVI A, 76H
            CALL EMIT_BT

            ; Compute OUT_LEN = OUT_PTR - 2800H
            LHLD OUT_PTR
            LXI D, OUT_BASE
            MOV A, L
            SUB E
            MOV L, A
            MOV A, H
            SBB D
            MOV H, A
            SHLD OUT_LEN

            MVI A, 01H
            STA COMP_OK
            HLT

COMP_ERR:
            STA ERR_CODE
            XRA A
            STA COMP_OK
            HLT

; ------------------------------------------------------------------------------
; EMIT_PRE: Copy 467-byte Q8.8 fixed-point runtime library to 2800H..29D2H
; ------------------------------------------------------------------------------
EMIT_PRE:
            LXI H, PRE_DAT
            LXI B, PRE_LEN
EP_LP:
            MOV A, M
            CALL EMIT_BT
            INX H
            DCX B
            MOV A, B
            ORA C
            JNZ EP_LP
            RET

; Q8.8 Runtime Preamble (467 bytes -> 2800H..29D2H; entry JMP 29D3H)
PRE_DAT:
            DB 031H, 0FFH, 0FFH, 021H, 000H, 03AH, 022H, 030H, 07FH, 0AFH, 032H, 000H
            DB 03AH, 0C3H, 0D3H, 029H, 07DH, 02FH, 06FH, 07CH, 02FH, 067H, 023H, 0C9H
            DB 07BH, 02FH, 05FH, 07AH, 02FH, 057H, 013H, 0C9H, 0CDH, 018H, 028H, 019H
            DB 0C9H, 07CH, 0AAH, 0E6H, 080H, 032H, 035H, 07FH, 07CH, 0B7H, 0F2H, 034H
            DB 028H, 0CDH, 010H, 028H, 07AH, 0B7H, 0F2H, 03CH, 028H, 0CDH, 018H, 028H
            DB 001H, 000H, 000H, 03EH, 010H, 032H, 034H, 07FH, 07DH, 0E6H, 001H, 0CAH
            DB 053H, 028H, 079H, 083H, 04FH, 078H, 08AH, 047H, 0C3H, 054H, 028H, 0B7H
            DB 078H, 01FH, 047H, 079H, 01FH, 04FH, 07CH, 01FH, 067H, 07DH, 01FH, 06FH
            DB 03AH, 034H, 07FH, 03DH, 032H, 034H, 07FH, 0C2H, 044H, 028H, 06CH, 061H
            DB 03AH, 035H, 07FH, 0B7H, 0C8H, 0C3H, 010H, 028H, 07AH, 0B3H, 0C2H, 07DH
            DB 028H, 021H, 000H, 000H, 0C9H, 07CH, 0AAH, 0E6H, 080H, 032H, 035H, 07FH
            DB 07CH, 0B7H, 0F2H, 08CH, 028H, 0CDH, 010H, 028H, 07AH, 0B7H, 0F2H, 094H
            DB 028H, 0CDH, 018H, 028H, 0EBH, 022H, 032H, 07FH, 0EBH, 01EH, 000H, 001H
            DB 000H, 000H, 03EH, 018H, 032H, 034H, 07FH, 07BH, 087H, 05FH, 07DH, 017H
            DB 06FH, 07CH, 017H, 067H, 079H, 017H, 04FH, 078H, 017H, 047H, 016H, 000H
            DB 0D2H, 0B9H, 028H, 016H, 001H, 07AH, 0B7H, 0C2H, 0D2H, 028H, 03AH, 033H
            DB 07FH, 0B8H, 0DAH, 0D2H, 028H, 0C2H, 0E1H, 028H, 03AH, 032H, 07FH, 0B9H
            DB 0DAH, 0D2H, 028H, 0C2H, 0E1H, 028H, 03AH, 032H, 07FH, 057H, 079H, 092H
            DB 04FH, 03AH, 033H, 07FH, 057H, 078H, 09AH, 047H, 01CH, 03AH, 034H, 07FH
            DB 03DH, 032H, 034H, 07FH, 0C2H, 0A3H, 028H, 065H, 06BH, 03AH, 035H, 07FH
            DB 0B7H, 0C8H, 0C3H, 010H, 028H, 07CH, 0BAH, 0C2H, 003H, 029H, 07DH, 0BBH
            DB 0C2H, 003H, 029H, 021H, 000H, 001H, 0C9H, 021H, 000H, 000H, 0C9H, 0EBH
            DB 07CH, 0AAH, 0E6H, 080H, 0CAH, 018H, 029H, 07CH, 0E6H, 080H, 0CAH, 0FFH
            DB 028H, 0C3H, 003H, 029H, 07AH, 0BCH, 0DAH, 0FFH, 028H, 0C2H, 003H, 029H
            DB 07BH, 0BDH, 0DAH, 0FFH, 028H, 0C3H, 003H, 029H, 0E5H, 02AH, 030H, 07FH
            DB 077H, 023H, 022H, 030H, 07FH, 036H, 000H, 0E1H, 0C9H, 032H, 036H, 07FH
            DB 07CH, 0E6H, 080H, 0CAH, 046H, 029H, 03EH, 02DH, 0CDH, 028H, 029H, 0CDH
            DB 010H, 028H, 0E5H, 07CH, 006H, 000H, 00EH, 000H, 0FEH, 064H, 0DAH, 057H
            DB 029H, 0D6H, 064H, 004H, 0C3H, 04CH, 029H, 0FEH, 00AH, 0DAH, 062H, 029H
            DB 0D6H, 00AH, 00CH, 0C3H, 057H, 029H, 057H, 078H, 0B7H, 0CAH, 076H, 029H
            DB 0C6H, 030H, 0CDH, 028H, 029H, 079H, 0C6H, 030H, 0CDH, 028H, 029H, 0C3H
            DB 080H, 029H, 079H, 0B7H, 0CAH, 080H, 029H, 0C6H, 030H, 0CDH, 028H, 029H
            DB 07AH, 0C6H, 030H, 0CDH, 028H, 029H, 0E1H, 03AH, 036H, 07FH, 0FEH, 00EH
            DB 0CAH, 094H, 029H, 07DH, 0B7H, 0CAH, 0CDH, 029H, 03EH, 02EH, 0CDH, 028H
            DB 029H, 026H, 000H, 029H, 029H, 044H, 04DH, 029H, 029H, 029H, 054H, 05DH
            DB 029H, 019H, 009H, 011H, 080H, 000H, 019H, 07CH, 0FEH, 064H, 0DAH, 0B3H
            DB 029H, 03EH, 063H, 00EH, 000H, 0FEH, 00AH, 0DAH, 0C0H, 029H, 0D6H, 00AH
            DB 00CH, 0C3H, 0B5H, 029H, 057H, 079H, 0C6H, 030H, 0CDH, 028H, 029H, 07AH
            DB 0C6H, 030H, 0CDH, 028H, 029H, 03EH, 00AH, 0CDH, 028H, 029H, 0C9H

; ==============================================================================
;                          PARSER & CODE GENERATOR
; ==============================================================================

; program -> stmt*
PARSE_PG:
            LDA TOK_TYPE
            CPI TOK_EOF
            RZ
            CALL PARSE_STMT
            JMP PARSE_PG

; stmt -> decl | print | if | while | assign
PARSE_STMT:
            LDA TOK_TYPE
            CPI TOK_INT
            JZ PS_INT
            CPI TOK_DOUBLE
            JZ PS_DBL
            CPI TOK_PRINT
            JZ PS_PRINT
            CPI TOK_IF
            JZ PS_IF
            CPI TOK_WHILE
            JZ PS_WHILE
            CPI TOK_IDENT
            JZ PS_ASSIGN
            MVI A, 01H
            JMP COMP_ERR

PS_INT:
            MVI A, TOK_INT
            JMP PARSE_DC
PS_DBL:
            MVI A, TOK_DOUBLE
            JMP PARSE_DC
PS_PRINT:
            JMP PARSE_PR
PS_IF:
            JMP PARSE_IF
PS_WHILE:
            JMP PARSE_WH
PS_ASSIGN:
            JMP PARSE_AS

; decl -> ('int' | 'double') IDENT ('=' expr)? ';'
PARSE_DC:
            STA DECL_TY
            CALL GET_TK
            LDA TOK_TYPE
            CPI TOK_IDENT
            JZ DC_IDOK
            MVI A, 01H
            JMP COMP_ERR
DC_IDOK:
            LDA DECL_TY
            CALL SYM_ADD         ; DE = 2-byte storage addr
            PUSH D
            CALL GET_TK
            LDA TOK_TYPE
            CPI TOK_EQUAL
            JNZ DC_NOINIT
            CALL GET_TK
            CALL PARSE_EX        ; HL = value (Q8.8)
            LDA DECL_TY
            CPI TOK_INT
            JNZ DC_STORE
            ; Truncate fractional byte L = 00H for int variables
            MVI A, 2EH           ; MVI L, 00H
            CALL EMIT_BT
            XRA A
            CALL EMIT_BT
DC_STORE:
            POP D
            CALL EMIT_SHLD
            JMP DC_SEMI
DC_NOINIT:
            ; Zero-initialize uninitialized variable
            POP D
            MVI A, 21H           ; LXI H, 0000H
            CALL EMIT_BT
            XRA A
            CALL EMIT_BT
            CALL EMIT_BT
            CALL EMIT_SHLD
DC_SEMI:
            MVI B, TOK_SEMI
            CALL EXPECT
            RET

; assign -> IDENT '=' expr ';'
PARSE_AS:
            CALL SYM_LK          ; DE = addr, B = sym_type
            JC AS_FOUND
            MVI A, 02H           ; undeclared identifier
            JMP COMP_ERR
AS_FOUND:
            PUSH B               ; B = symbol type
            PUSH D               ; DE = var addr
            CALL GET_TK
            MVI B, TOK_EQUAL
            CALL EXPECT
            CALL PARSE_EX
            POP D
            POP B
            MOV A, B
            CPI TOK_INT
            JNZ AS_ST
            MVI A, 2EH           ; MVI L, 00H
            CALL EMIT_BT
            XRA A
            CALL EMIT_BT
AS_ST:
            CALL EMIT_SHLD
            MVI B, TOK_SEMI
            CALL EXPECT
            RET

; print -> 'print' '(' expr ')' ';'
PARSE_PR:
            CALL GET_TK
            MVI B, TOK_LPAREN
            CALL EXPECT
            CALL PARSE_EX        ; CUR_TYPE = 01H or 0EH
            MVI B, TOK_RPAREN
            CALL EXPECT
            MVI B, TOK_SEMI
            CALL EXPECT
            ; Emit: MVI A, <CUR_TYPE>; CALL RT_OUT_VAL
            MVI A, 3EH
            CALL EMIT_BT
            LDA CUR_TYPE
            CALL EMIT_BT
            LXI D, RT_OUT_VAL
            CALL EMIT_CALL
            RET

; block -> '{' stmt* '}'
PARSE_BLK:
            MVI B, TOK_LBRACE
            CALL EXPECT
BK_LP:
            LDA TOK_TYPE
            CPI TOK_RBRACE
            JZ BK_DN
            CPI TOK_EOF
            JZ BK_ERR
            CALL PARSE_STMT
            JMP BK_LP
BK_ERR:
            MVI A, 01H
            JMP COMP_ERR
BK_DN:
            CALL GET_TK          ; consume '}'
            RET

; if -> 'if' '(' expr ')' block ('else' block)?
PARSE_IF:
            CALL GET_TK
            MVI B, TOK_LPAREN
            CALL EXPECT
            CALL PARSE_EX
            MVI B, TOK_RPAREN
            CALL EXPECT

            ; Emit: MOV A, H; ORA L; JZ <patch_else>
            MVI A, 7CH           ; MOV A, H
            CALL EMIT_BT
            MVI A, 0B5H          ; ORA L
            CALL EMIT_BT
            MVI A, 0CAH          ; JZ addr
            CALL EMIT_BT
            LHLD OUT_PTR
            PUSH H               ; save patch address for JZ target
            XRA A
            CALL EMIT_BT
            CALL EMIT_BT

            CALL PARSE_BLK

            LDA TOK_TYPE
            CPI TOK_ELSE
            JNZ IF_NOELSE

            ; Emit: JMP <patch_end>
            MVI A, 0C3H
            CALL EMIT_BT
            LHLD OUT_PTR         ; DE = JMP operand patch addr
            XCHG
            XRA A
            CALL EMIT_BT
            CALL EMIT_BT

            ; Patch JZ target -> current OUT_PTR (start of else block)
            POP H                ; HL = JZ patch addr
            PUSH D               ; save JMP patch addr
            CALL PATCH_HERE

            CALL GET_TK          ; consume 'else'
            CALL PARSE_BLK

            ; Patch JMP target -> current OUT_PTR (after else)
            POP H
            CALL PATCH_HERE
            RET

IF_NOELSE:
            POP H
            CALL PATCH_HERE
            RET

; while -> 'while' '(' expr ')' block
PARSE_WH:
            CALL GET_TK
            LHLD OUT_PTR
            PUSH H               ; save loop head address
            MVI B, TOK_LPAREN
            CALL EXPECT
            CALL PARSE_EX
            MVI B, TOK_RPAREN
            CALL EXPECT

            ; Emit: MOV A, H; ORA L; JZ <patch_exit>
            MVI A, 7CH
            CALL EMIT_BT
            MVI A, 0B5H
            CALL EMIT_BT
            MVI A, 0CAH
            CALL EMIT_BT
            LHLD OUT_PTR
            PUSH H               ; save exit JZ patch addr
            XRA A
            CALL EMIT_BT
            CALL EMIT_BT

            CALL PARSE_BLK

            ; Emit JMP loop_head
            POP H                ; exit JZ patch addr
            POP D                ; loop_head addr
            PUSH H               ; keep exit JZ patch addr
            MVI A, 0C3H
            CALL EMIT_BT
            MOV A, E
            CALL EMIT_BT
            MOV A, D
            CALL EMIT_BT

            ; Patch exit JZ -> current OUT_PTR
            POP H
            CALL PATCH_HERE
            RET

; expr -> simple ( ('>' | '<' | '==') simple )?
PARSE_EX:
            CALL PARSE_SM
            LDA TOK_TYPE
            CPI TOK_GT
            JZ EX_REL
            CPI TOK_LT
            JZ EX_REL
            CPI TOK_EQEQ
            JZ EX_REL
            RET
EX_REL:
            PUSH PSW             ; save relational token
            LDA CUR_TYPE
            PUSH PSW
            MVI A, 0E5H          ; PUSH H
            CALL EMIT_BT
            CALL GET_TK
            CALL PARSE_SM
            POP PSW              ; discard left type (rel result is int/bool 01H)
            MVI A, 0EBH          ; XCHG (DE = right)
            CALL EMIT_BT
            MVI A, 0E1H          ; POP H (HL = left)
            CALL EMIT_BT
            POP PSW              ; A = relational token
            CPI TOK_GT
            JZ EX_GT
            CPI TOK_LT
            JZ EX_LT
            LXI D, RT_EQ16
            JMP EX_CALL
EX_GT:
            LXI D, RT_GT16
            JMP EX_CALL
EX_LT:
            LXI D, RT_LT16
EX_CALL:
            CALL EMIT_CALL
            MVI A, TOK_INT
            STA CUR_TYPE
            RET

; simple -> term ( ('+' | '-') term )*
PARSE_SM:
            CALL PARSE_TM
SM_LP:
            LDA TOK_TYPE
            CPI TOK_PLUS
            JZ SM_OP
            CPI TOK_MINUS
            JZ SM_OP
            RET
SM_OP:
            PUSH PSW             ; save operator (+ / -)
            LDA CUR_TYPE
            PUSH PSW             ; save left type
            MVI A, 0E5H          ; PUSH H
            CALL EMIT_BT
            CALL GET_TK
            CALL PARSE_TM
            ; Promote CUR_TYPE if left was TOK_DOUBLE
            POP PSW
            CPI TOK_DOUBLE
            JNZ SM_TYOK
            STA CUR_TYPE
SM_TYOK:
            MVI A, 0EBH          ; XCHG (DE = right)
            CALL EMIT_BT
            MVI A, 0E1H          ; POP H (HL = left)
            CALL EMIT_BT
            POP PSW
            CPI TOK_PLUS
            JZ SM_ADD
            LXI D, RT_SUB16
            CALL EMIT_CALL
            JMP SM_LP
SM_ADD:
            MVI A, 19H           ; DAD D (HL = HL + DE)
            CALL EMIT_BT
            JMP SM_LP

; term -> factor ( ('*' | '/') factor )*
PARSE_TM:
            CALL PARSE_FC
TM_LP:
            LDA TOK_TYPE
            CPI TOK_STAR
            JZ TM_OP
            CPI TOK_SLASH
            JZ TM_OP
            RET
TM_OP:
            PUSH PSW
            LDA CUR_TYPE
            PUSH PSW
            MVI A, 0E5H          ; PUSH H
            CALL EMIT_BT
            CALL GET_TK
            CALL PARSE_FC
            POP PSW
            CPI TOK_DOUBLE
            JNZ TM_TYOK
            STA CUR_TYPE
TM_TYOK:
            MVI A, 0EBH          ; XCHG
            CALL EMIT_BT
            MVI A, 0E1H          ; POP H
            CALL EMIT_BT
            POP PSW
            CPI TOK_STAR
            JZ TM_MUL
            LXI D, RT_FDIV16
            CALL EMIT_CALL
            JMP TM_LP
TM_MUL:
            LXI D, RT_FMUL16
            CALL EMIT_CALL
            JMP TM_LP

; factor -> '-' factor | '(' expr ')' | NUM | FLOAT | IDENT
PARSE_FC:
            LDA TOK_TYPE
            CPI TOK_MINUS
            JZ FC_NEG
            CPI TOK_LPAREN
            JZ FC_PAR
            CPI TOK_NUM
            JZ FC_NUM
            CPI TOK_FLOAT
            JZ FC_FLT
            CPI TOK_IDENT
            JZ FC_ID
            MVI A, 01H
            JMP COMP_ERR

FC_NEG:
            ; Emit: 0 - factor
            MVI A, 21H           ; LXI H, 0000H
            CALL EMIT_BT
            XRA A
            CALL EMIT_BT
            CALL EMIT_BT
            MVI A, 0E5H          ; PUSH H
            CALL EMIT_BT
            CALL GET_TK
            CALL PARSE_FC
            MVI A, 0EBH          ; XCHG
            CALL EMIT_BT
            MVI A, 0E1H          ; POP H
            CALL EMIT_BT
            LXI D, RT_SUB16
            CALL EMIT_CALL
            RET

FC_PAR:
            CALL GET_TK
            CALL PARSE_EX
            MVI B, TOK_RPAREN
            CALL EXPECT
            RET

FC_NUM:
            MVI A, TOK_INT
            STA CUR_TYPE
            JMP FC_EMIT_LIT
FC_FLT:
            MVI A, TOK_DOUBLE
            STA CUR_TYPE
FC_EMIT_LIT:
            MVI A, 21H           ; LXI H, TOK_Q88
            CALL EMIT_BT
            LHLD TOK_Q88
            MOV A, L
            CALL EMIT_BT
            MOV A, H
            CALL EMIT_BT
            CALL GET_TK
            RET

FC_ID:
            CALL SYM_LK          ; DE = addr, B = type
            JC FC_IDOK
            MVI A, 02H
            JMP COMP_ERR
FC_IDOK:
            MOV A, B
            STA CUR_TYPE
            MVI A, 2AH           ; LHLD addr
            CALL EMIT_BT
            MOV A, E
            CALL EMIT_BT
            MOV A, D
            CALL EMIT_BT
            CALL GET_TK
            RET

; ==============================================================================
;                          CODE EMISSION HELPERS
; ==============================================================================
EXPECT:
            LDA TOK_TYPE
            CMP B
            JZ EXP_OK
            MVI A, 01H
            JMP COMP_ERR
EXP_OK:
            CALL GET_TK
            RET

EMIT_BT:
            PUSH H
            LHLD OUT_PTR
            MOV M, A
            INX H
            SHLD OUT_PTR
            POP H
            RET

EMIT_SHLD:
            MVI A, 22H           ; SHLD addr
            CALL EMIT_BT
            MOV A, E
            CALL EMIT_BT
            MOV A, D
            CALL EMIT_BT
            RET

EMIT_CALL:
            MVI A, 0CDH          ; CALL addr
            CALL EMIT_BT
            MOV A, E
            CALL EMIT_BT
            MOV A, D
            CALL EMIT_BT
            RET

; Write current OUT_PTR into 2 bytes at [HL]
PATCH_HERE:
            XCHG                 ; DE = patch slot addr
            LHLD OUT_PTR         ; HL = current target
            MOV A, L
            STAX D
            INX D
            MOV A, H
            STAX D
            RET

; ==============================================================================
;                            EXTENDED 8085 LEXER
; ==============================================================================
GET_TK:
            PUSH H
            PUSH D
            PUSH B
            LHLD SRC_PTR

GT_SKIP:
            MOV A, M
            ORA A
            JZ GT_EOF
            CPI 20H
            JZ GT_ADV
            CPI 09H
            JZ GT_ADV
            CPI 0AH
            JZ GT_ADV
            CPI 0DH
            JZ GT_ADV
            CPI 23H              ; '#'
            JZ GT_CMT
            CPI 2FH              ; '/'
            JNZ GT_CHK
            INX H
            MOV A, M
            CPI 2FH
            JZ GT_CMT
            DCX H
            MOV A, M
            JMP GT_CHK
GT_CMT:
            INX H
            MOV A, M
            ORA A
            JZ GT_EOF
            CPI 0AH
            JZ GT_ADV
            JMP GT_CMT
GT_ADV:
            INX H
            JMP GT_SKIP

GT_EOF:
            XRA A
            STA TOK_TYPE
            STA TOK_VAL
            JMP GT_LOG

GT_CHK:
            CPI 2BH              ; '+'
            MVI B, TOK_PLUS
            JZ GT_1C
            CPI 2DH              ; '-'
            MVI B, TOK_MINUS
            JZ GT_1C
            CPI 2AH              ; '*'
            MVI B, TOK_STAR
            JZ GT_1C
            CPI 2FH              ; '/'
            MVI B, TOK_SLASH
            JZ GT_1C
            CPI 3BH              ; ';'
            MVI B, TOK_SEMI
            JZ GT_1C
            CPI 3EH              ; '>'
            MVI B, TOK_GT
            JZ GT_1C
            CPI 3CH              ; '<'
            MVI B, TOK_LT
            JZ GT_1C
            CPI 28H              ; '('
            MVI B, TOK_LPAREN
            JZ GT_1C
            CPI 29H              ; ')'
            MVI B, TOK_RPAREN
            JZ GT_1C
            CPI 7BH              ; '{'
            MVI B, TOK_LBRACE
            JZ GT_1C
            CPI 7DH              ; '}'
            MVI B, TOK_RBRACE
            JZ GT_1C
            CPI 3DH              ; '=' or '=='
            JZ GT_EQ
            CALL IS_LET
            JC GT_WORD
            CALL IS_DIG
            JC GT_NUM
            MVI A, 01H
            JMP COMP_ERR

GT_1C:
            MOV A, B
            STA TOK_TYPE
            XRA A
            STA TOK_VAL
            INX H
            JMP GT_LOG

GT_EQ:
            INX H
            MOV A, M
            CPI 3DH              ; '=='
            JZ GT_EQ2
            MVI A, TOK_EQUAL
            STA TOK_TYPE
            XRA A
            STA TOK_VAL
            JMP GT_LOG
GT_EQ2:
            INX H
            MVI A, TOK_EQEQ
            STA TOK_TYPE
            XRA A
            STA TOK_VAL
            JMP GT_LOG

; ---- Identifier or Keyword ----
GT_WORD:
            LXI D, TOK_NAME
            MVI C, 00H
GW_LP:
            MOV A, M
            CALL IS_ALNUM
            JNC GW_DN
            MOV A, C
            CPI 08H
            JNC GW_SKP
            MOV A, M
            STAX D
            INX D
            INR C
GW_SKP:
            INX H
            JMP GW_LP
GW_DN:
            XRA A
            STAX D
            ; Match keywords: int, double, print, if, else, while
            LXI D, KW_INT
            CALL KW_CMP
            MVI A, TOK_INT
            JZ GW_KW
            LXI D, KW_DBL
            CALL KW_CMP
            MVI A, TOK_DOUBLE
            JZ GW_KW
            LXI D, KW_PRT
            CALL KW_CMP
            MVI A, TOK_PRINT
            JZ GW_KW
            LXI D, KW_IF
            CALL KW_CMP
            MVI A, TOK_IF
            JZ GW_KW
            LXI D, KW_ELS
            CALL KW_CMP
            MVI A, TOK_ELSE
            JZ GW_KW
            LXI D, KW_WHL
            CALL KW_CMP
            MVI A, TOK_WHILE
            JZ GW_KW

            MVI A, TOK_IDENT
            STA TOK_TYPE
            LDA TOK_NAME
            STA TOK_VAL
            JMP GT_LOG
GW_KW:
            STA TOK_TYPE
            XRA A
            STA TOK_VAL
            JMP GT_LOG

; ---- Integer or Double (Q8.8) Literal ----
GT_NUM:
            MVI B, 00H
GN_LP:
            MOV A, M
            CALL IS_DIG
            JNC GN_DOT
            MOV A, B
            ADD A
            MOV C, A
            ADD A
            ADD A
            ADD C                ; 10*B
            MOV C, A
            MOV A, M
            SUI 30H
            ADD C
            MOV B, A
            INX H
            JMP GN_LP
GN_DOT:
            MOV A, M
            CPI 2EH              ; '.'
            JZ GN_FLT
            MOV A, B
            STA TOK_VAL
            STA TOK_Q88 + 1      ; high byte = integer
            XRA A
            STA TOK_Q88          ; low byte = 00H
            MVI A, TOK_NUM
            STA TOK_TYPE
            JMP GT_LOG

GN_FLT:
            MOV A, B
            STA FRAC_INT
            INX H                ; skip '.'
            ; Keep HL as source ptr; store fractional state in RAM
            XRA A
            STA FRAC_CNT
            LXI D, 0000H
            XCHG
            SHLD FRAC_VAL
            XCHG                 ; HL back to source ptr
GF_LP:
            MOV A, M
            CALL IS_DIG
            JNC GF_COMP
            LDA FRAC_CNT
            CPI 03H
            JNC GF_SKP           ; ignore > 3 fractional digits without overflow
            INR A
            STA FRAC_CNT
            PUSH H               ; save source ptr
            MOV A, M
            SUI 30H
            MOV E, A
            MVI D, 00H           ; DE = digit
            LHLD FRAC_VAL
            ; HL = HL*10 + DE
            MOV B, H
            MOV C, L
            DAD H                ; 2x
            DAD H                ; 4x
            DAD B                ; 5x
            DAD H                ; 10x
            DAD D                ; 10x + d
            SHLD FRAC_VAL
            POP H
GF_SKP:
            INX H
            JMP GF_LP

GF_COMP:
            PUSH H               ; save source ptr
            LHLD FRAC_VAL        ; HL = frac integer (0..999)
            LDA FRAC_CNT
            ORA A
            JZ GF_Z
            CPI 01H
            JZ GF_D1
            CPI 02H
            JZ GF_D2
            ; count == 3: (frac * 32 + 62) / 125
            DAD H
            DAD H
            DAD H
            DAD H
            DAD H                ; * 32
            LXI D, 003EH         ; + 62
            DAD D
            MVI B, 7DH           ; / 125
            JMP GF_DIV
GF_D1:
            ; count == 1: (frac * 256 + 5) / 10
            MOV H, L
            MVI L, 05H
            MVI B, 0AH
            JMP GF_DIV
GF_D2:
            ; count == 2: (frac * 64 + 12) / 25
            DAD H
            DAD H
            DAD H
            DAD H
            DAD H
            DAD H                ; * 64
            LXI D, 000CH         ; + 12
            DAD D
            MVI B, 19H           ; / 25
GF_DIV:
            ; Divide 16-bit HL by 8-bit B -> C = quotient
            LXI D, 0000H         ; wait: DE = B
            MOV E, B
            LXI B, 0000H         ; BC = quotient
GF_DLP:
            MOV A, H
            ORA A
            JNZ GF_SUB
            MOV A, L
            CMP E
            JC GF_DDN
GF_SUB:
            MOV A, L
            SUB E
            MOV L, A
            MOV A, H
            SBI 00H
            MOV H, A
            INX B
            JMP GF_DLP
GF_DDN:
            MOV A, B
            ORA A
            JZ GF_NCLMP
            MVI C, 0FFH
GF_NCLMP:
            MOV A, C
            JMP GF_STORE
GF_Z:
            XRA A
GF_STORE:
            STA TOK_Q88          ; low byte = fractional byte
            STA TOK_VAL
            LDA FRAC_INT
            STA TOK_Q88 + 1      ; high byte = integer byte
            MVI A, TOK_FLOAT
            STA TOK_TYPE
            POP H                ; restore source ptr

GT_LOG:
            SHLD SRC_PTR
            ; Append (TOK_TYPE, TOK_VAL) to 3C00H token stream dump
            LHLD TOK_PTR
            LDA TOK_TYPE
            MOV M, A
            INX H
            LDA TOK_VAL
            MOV M, A
            INX H
            SHLD TOK_PTR
            LDA TOK_TYPE
            ORA A
            JZ GT_NOINC
            LDA TOK_CNT
            INR A
            STA TOK_CNT
GT_NOINC:
            POP B
            POP D
            POP H
            RET

; Keyword ASCIIZ strings
KW_INT:     DB 69H, 6EH, 74H, 00H
KW_DBL:     DB 64H, 6FH, 75H, 62H, 6CH, 65H, 00H
KW_PRT:     DB 70H, 72H, 69H, 6EH, 74H, 00H
KW_IF:      DB 69H, 66H, 00H
KW_ELS:     DB 65H, 6CH, 73H, 65H, 00H
KW_WHL:     DB 77H, 68H, 69H, 6CH, 65H, 00H

; Compare TOK_NAME with [DE]; Z=1 if equal
KW_CMP:
            PUSH H
            LXI H, TOK_NAME
KC_LP:
            LDAX D
            CMP M
            JNZ KC_NO
            ORA A
            JZ KC_OK
            INX H
            INX D
            JMP KC_LP
KC_OK:
            POP H
            XRA A
            RET
KC_NO:
            POP H
            MVI A, 01H
            ORA A
            RET

; ==============================================================================
;                        TYPED SYMBOL TABLE (3000H+)
;   Entry layout (12 bytes):
;     0..8 : name (8 chars + NUL)
;     9    : type (01H = int, 0EH = double)
;     10..11: 2-byte runtime storage address (3800H+)
; ==============================================================================
SYM_ADD:
            PUSH H
            PUSH B
            MOV B, A             ; B = type
            LHLD SYM_NPTR
            LXI D, TOK_NAME
            MVI C, 09H
SA_CP:
            LDAX D
            MOV M, A
            INX H
            INX D
            DCR C
            JNZ SA_CP

            MOV M, B             ; offset 9 = type
            INX H
            PUSH H               ; save addr field ptr

            LHLD VAR_NEXT
            XCHG                 ; DE = allocated var addr
            LXI H, 0002H         ; 2 bytes Q8.8 per variable
            DAD D
            SHLD VAR_NEXT

            POP H
            MOV M, E
            INX H
            MOV M, D
            INX H
            SHLD SYM_NPTR

            LDA SYM_CNT
            INR A
            STA SYM_CNT
            POP B
            POP H
            RET

; Returns: Carry=1 if found, DE = var addr, B = type
SYM_LK:
            PUSH H
            LDA SYM_CNT
            ORA A
            JZ SL_NF
            MOV C, A
            LXI H, SYM_BASE
SL_LP:
            PUSH H
            PUSH B
            CALL STR_CM
            POP B
            POP H
            JZ SL_FD
            LXI D, 000CH         ; 12 bytes per entry
            DAD D
            DCR C
            JNZ SL_LP
SL_NF:
            POP H
            STC
            CMC
            RET
SL_FD:
            LXI D, 0009H
            DAD D
            MOV B, M             ; B = symbol type
            INX H
            MOV E, M
            INX H
            MOV D, M
            STC
            POP H
            RET

STR_CM:
            LXI D, TOK_NAME
SC_LP:
            LDAX D
            CMP M
            JNZ SC_RET
            ORA A
            JZ SC_RET
            INX H
            INX D
            JMP SC_LP
SC_RET:
            RET

IS_LET:
            CPI 41H
            JC NO_C
            CPI 5BH
            JC YES_C
            CPI 61H
            JC NO_C
            CPI 7BH
            JC YES_C
            CPI 5FH              ; '_'
            JZ YES_C
NO_C:       STC
            CMC
            RET
YES_C:      STC
            RET

IS_DIG:
            CPI 30H
            JC NO_C
            CPI 3AH
            JC YES_C
            JMP NO_C

IS_ALNUM:
            CALL IS_LET
            RC
            JMP IS_DIG
