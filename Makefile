PYTHON = .venv/bin/python
.PHONY: audit pilot develop encoder-pilot freeze final report resume test followup improve improvement-report
audit pilot develop encoder-pilot freeze final resume:
	$(PYTHON) src/lineup.py $@
report:
	$(PYTHON) src/lineup.py report
test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests
followup:
	$(PYTHON) src/followup.py
improve:
	$(PYTHON) src/improvements.py
improvement-report:
	$(PYTHON) src/improvement_report.py
