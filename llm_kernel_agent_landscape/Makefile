.PHONY: validate mermaid swimlanes generate-readme-zh sync-readme render svg pptx drawio all clean

validate:
	python scripts/validate_entries.py

mermaid:
	python scripts/render_mermaid.py

swimlanes:
	python scripts/render_swimlanes.py

generate-readme-zh:
	python scripts/generate_readme_zh.py

sync-readme: render
	python scripts/sync_readme.py

render: mermaid swimlanes

svg:
	python scripts/render_landscape.py --view report
	python scripts/render_landscape.py --view full

pptx:
	python scripts/render_pptx.py

drawio:
	python scripts/render_drawio.py

all: validate generate-readme-zh sync-readme

clean:
	rm -f figures/*.svg figures/*.png figures/*.pdf figures/*.pptx figures/*.drawio figures/*.mmd
