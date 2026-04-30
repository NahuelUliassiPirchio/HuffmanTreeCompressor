CXX      ?= g++
CXXFLAGS ?= -O2 -Wall -std=c++17

SRC      := src/TP\ Huffman.cpp
BUILD    := build
TARGET   := $(BUILD)/huffman

.PHONY: all clean run

all: $(TARGET)

$(TARGET): $(SRC) $(wildcard src/**/*.hpp) $(wildcard src/*.hpp)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ $(SRC)

clean:
	rm -rf $(BUILD)
