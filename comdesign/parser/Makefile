# Makefile for MiniC Syntax Parser (Flex + Bison)

CC    = gcc
CFLAGS = -Wall -Wextra -O2
FLEX  = flex
BISON = bison

TARGET   = parser
LEX_SRC  = parser.l
YACC_SRC = parser.y
LEX_GEN  = lex.yy.c
YACC_GEN = parser.tab.c
YACC_HDR = parser.tab.h

all: $(TARGET)

$(TARGET): $(LEX_GEN) $(YACC_GEN)
	$(CC) $(CFLAGS) -o $(TARGET) $(YACC_GEN) $(LEX_GEN)

$(LEX_GEN): $(LEX_SRC)
	$(FLEX) $(LEX_SRC)

$(YACC_GEN) $(YACC_HDR): $(YACC_SRC)
	$(BISON) -d -Wall $(YACC_SRC)

run: $(TARGET)
	./$(TARGET)

# Runs the three accepted samples plus one expected-rejection sample.
test: $(TARGET)
	@echo "=== TEST 1: Reference Program (expect ACCEPTED) ==="
	./$(TARGET) sample1.mc
	@echo "\n=== TEST 2: Parenthesized Grouping (expect ACCEPTED) ==="
	./$(TARGET) sample2.mc
	@echo "\n=== TEST 3: Comparison Operators (expect ACCEPTED) ==="
	./$(TARGET) sample3.mc
	@echo "\n=== TEST 4: Syntax Error Detection (expect REJECTED, exit 1) ==="
	-./$(TARGET) error_sample.mc

pdf:
	pdflatex -interaction=nonstopmode report.tex
	pdflatex -interaction=nonstopmode report.tex
	rm -f report.aux report.log report.out

clean:
	rm -f $(TARGET) $(LEX_GEN) $(YACC_GEN) $(YACC_HDR) report.aux report.log report.out

.PHONY: all run test clean pdf
