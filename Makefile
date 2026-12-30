SHELL := /bin/sh

.PHONY: all build run play trail vigil lab starter new apps check test bench smoke

all: build

build:
	mkdir -p build
	blood build gallery.main --release --opt 3 -o build/vena
	blood build relay.main --release --opt 3 -o build/relay
	blood build trail.main --release --opt 3 -o build/trail
	blood build vigil.main --release --opt 3 -o build/vigil
	blood build lab.main --release --opt 3 -o build/lab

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

check:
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

test: check
	BLOOD_NO_VERDICT_CACHE=1 blood test --release --offline

bench: build
	./build/lab --bench 1000
	./build/vena --scene wave --count 10000 --bench-cpu
	./build/vena --scene wave --count 10000 --bench
	./build/relay --bench

smoke: build
	./scripts/smoke.sh
