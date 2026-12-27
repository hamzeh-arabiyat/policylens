PYTHON ?= python
.PHONY: setup build demo run research report validate test api simulate qa
setup build demo run research report validate test api simulate qa:
	$(PYTHON) manage.py $@
