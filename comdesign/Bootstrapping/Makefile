.PHONY: test report clean

test:
	python3 verify_8085.py --export

report: test
	cd report && latexmk -xelatex -interaction=nonstopmode bootstrapping_report.tex
	cp -f report/bootstrapping_report.pdf Bootstrapping_Report.pdf
	cd report && latexmk -c

clean:
	cd report && rm -f *.aux *.log *.out *.toc *.xdv *.fdb_latexmk *.fls bootstrapping_report.pdf
	rm -f telemetry.json
