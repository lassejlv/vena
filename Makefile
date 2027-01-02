SHELL := /bin/sh

.PHONY: all build run play trail vigil lab starter new apps check test bench smoke outside review shaders

all: build

build:
	mkdir -p build
	blood build gallery.main --release --opt 3 -o build/vena
	blood build relay.main --release --opt 3 -o build/relay
	blood build trail.main --release --opt 3 -o build/trail
	blood build vigil.main --release --opt 3 -o build/vigil
	blood build lab.main --release --opt 3 -o build/lab
	blood build editor.main --release --opt 3 -o build/editor
	blood build inspect.main --release --opt 3 -o build/vena-inspect

lab:
	blood run lab.main --release

run:
	blood run gallery.main --release

play:
	blood run relay.main --release

trail:
	blood run trail.main --release

vigil:
	blood run vigil.main --release

starter:
	blood run game_starter.main --release

new:
	./scripts/new-game.sh "$(NAME)"

apps:
	./scripts/bundle.sh all

shaders:
	./scripts/shaders.sh --check

check:
	@if command -v glslc >/dev/null && command -v spirv-cross >/dev/null && command -v spirv-val >/dev/null; then ./scripts/shaders.sh --check; \
	else echo 'Shaders NOT checked: install glslc, spirv-tools and spirv-cross, then run make shaders'; fi
	python3 scripts/api.py
	@if [ -e LICENSE ] || [ -e vena/LICENSE ]; then cmp LICENSE vena/LICENSE; fi
	blood check --offline
	blood lint vena
	blood lint gallery
	blood lint lab
	blood lint relay
	blood lint trail
	blood lint vigil
	blood lint spin
	blood lint custom
	blood lint game_starter
	blood lint review
	blood lint inspect
	blood lint editor
	blood lint formats

# Some tests play a whole game, and a busy machine may take its time.
test: check
	BLOOD_TEST_TIMEOUT_MS=$${BLOOD_TEST_TIMEOUT_MS:-120000} BLOOD_NO_VERDICT_CACHE=1 blood test --release --offline

bench: build
	./build/lab --bench 1000
	./build/vena --scene wave --count 10000 --bench-cpu
	./build/vena --scene wave --count 10000 --bench
	./build/relay --bench

smoke: build
	./scripts/smoke.sh
	./scripts/outside.sh

# A game of its own in a clean folder outside this one, made from template/.
outside:
	./scripts/outside.sh

# Every camera path against its stored frames. See docs/performance.md.
review: build
	blood build review.main --release --opt 3 -o build/vena-review
	./scripts/review.sh
