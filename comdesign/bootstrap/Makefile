# Makefile for MiniC+ Bootstrap Compiler (Flex + Bison + Sema + TAC VM + C99/8085)

CC      = gcc
CFLAGS  = -Wall -Wextra -Werror -std=c99 -D_POSIX_C_SOURCE=200809L -O2
FLEX    = flex
BISON   = bison

TARGET  = minicc
LEX_GEN = lex.yy.c
TAB_GEN = bootstrap.tab.c
TAB_HDR = bootstrap.tab.h

SRCS    = $(TAB_GEN) $(LEX_GEN) sema.c ir_vm.c codegen.c main.c

all: $(TARGET)

$(TARGET): $(SRCS) ast.h
	$(CC) $(CFLAGS) -o $(TARGET) $(SRCS)

$(LEX_GEN): bootstrap.l $(TAB_HDR) ast.h
	$(FLEX) -o $(LEX_GEN) bootstrap.l

$(TAB_GEN) $(TAB_HDR): bootstrap.y ast.h
	$(BISON) -d -Wall -Werror -Wcounterexamples bootstrap.y

run: $(TARGET)
	./$(TARGET) --all

test: $(TARGET)
	bash bootstrap_verify.sh
	python3 verify_8085.py

bootstrap: test

clean:
	rm -f $(TARGET) $(LEX_GEN) $(TAB_GEN) $(TAB_HDR) /tmp/minicc_boot_*.c /tmp/minicc_boot_*.out

.PHONY: all run test bootstrap clean
