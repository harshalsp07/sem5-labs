.PHONY: all clean figures

all: figures sql_compiler_report.pdf

figures:
	cd .. && .venv/bin/python report/collect_metrics.py
	/usr/bin/python3 plot_figures.py

sql_compiler_report.pdf: sql_compiler_report.tex generated_values.tex
	latexmk -xelatex -interaction=nonstopmode sql_compiler_report.tex
	cp -f sql_compiler_report.pdf ../SQL_Query_Compiler_Report.pdf

clean:
	latexmk -C sql_compiler_report.tex
	rm -f sql_compiler_report.xdv
