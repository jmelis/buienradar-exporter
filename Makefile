.PHONY: build push all run test clean

# Container runtime (podman by default, can override with CONTAINER=docker)
CONTAINER ?= $(shell command -v podman 2>/dev/null || echo docker)

IMAGE_NAME := quay.io/jmelis/buienradar-exporter
IMAGE_TAG := latest
FULL_IMAGE := $(IMAGE_NAME):$(IMAGE_TAG)

all: build push

build:
	@echo "Building container image with $(CONTAINER) for linux/amd64: $(FULL_IMAGE)"
	$(CONTAINER) build --platform linux/amd64 -t $(FULL_IMAGE) .

push: build
	@echo "Pushing container image with $(CONTAINER): $(FULL_IMAGE)"
	$(CONTAINER) push $(FULL_IMAGE)

run:
	@echo "Running exporter locally with config.yaml using $(CONTAINER)"
	$(CONTAINER) run -p 9090:9090 -v $(PWD)/config.yaml:/config/config.yaml $(FULL_IMAGE)

test:
	@echo "Running exporter locally (non-containerized)"
	python exporter.py config.yaml

clean:
	@echo "Removing container image with $(CONTAINER): $(FULL_IMAGE)"
	$(CONTAINER) rmi $(FULL_IMAGE) || true
