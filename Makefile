.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara790 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara790 demo

grafico:
	./bin/ara790 grafico assets/grafico.svg

serve:
	./bin/ara790 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara790 grafico /tmp/ara790-grafico-check.svg
	diff assets/grafico.svg /tmp/ara790-grafico-check.svg
	./bin/ara790 demo > /dev/null
	./bin/ara790 validar exemplo/spec.json -- redimensionar praia.jpg --largura=1024 -f jpg --forcar > /dev/null
	./bin/ara790 gerar exemplo/spec.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
