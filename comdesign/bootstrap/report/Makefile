.PHONY: all clean figures

all: figures bootstrap_report.pdf

figures:
	python3 collect_bootstrap_metrics.py
	/usr/bin/python3 plot_bootstrap_figures.py

bootstrap_report.pdf: bootstrap_report.tex generated_bootstrap_values.tex
	latexmk -xelatex -interaction=nonstopmode bootstrap_report.tex
	cp -f bootstrap_report.pdf ../MiniC_Bootstrap_Report.pdf
	latexmk -c bootstrap_report.tex
	rm -f bootstrap_report.xdv

clean:
	latexmk -C bootstrap_report.tex
	rm -f bootstrap_report.xdv
