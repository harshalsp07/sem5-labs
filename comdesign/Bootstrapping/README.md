# Bootstrapping — early 8085 report and telemetry

This folder is the earlier bootstrapping submission: an Intel 8085 implementation of the
MiniC+ bootstrap compiler (`bootstrap_compiler.asm`), a verification script, measurement
telemetry, a Makefile, and the report PDF/LaTeX sources.

The expanded compiler implementation and its final report live in
[`../bootstrap/`](../bootstrap). The two folders are kept separate so the earlier report and
its measurements remain reproducible.

```bash
make          # rebuild the report
python verify_8085.py
```

See [`SIM8085.md`](./SIM8085.md) for the simulator workflow and
[`report/bootstrapping_report.pdf`](./report/bootstrapping_report.pdf) for the report.
