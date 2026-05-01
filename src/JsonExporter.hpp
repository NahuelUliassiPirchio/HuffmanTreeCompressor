#pragma once
#include <string>
#include <fstream>

// This header must be included after InfoByte and HuffmanTreeInfo are defined
// (i.e., after HuffmanSetup.hpp and the InfoByte struct in TP Huffman.cpp).
// Including HuffmanSetup.hpp here would transitively pull in std::stack via
// <fstream>, creating ambiguity with the project's custom stack<T>() function.

struct JsonExporter {
    std::string buf;
    bool firstStep = true;
};

static bool jexIsPrintable(unsigned int c) {
    return c >= 32 && c <= 126;
}

static std::string jexEscapeChar(unsigned int c) {
    if (c == '"')  return "\\\"";
    if (c == '\\') return "\\\\";
    return std::string(1, (char)c);
}

static void jexBeginStep(JsonExporter& jex, const std::string& type) {
    if (!jex.firstStep) jex.buf += ",\n";
    jex.firstStep = false;
    jex.buf += "    {\"type\":\"" + type + "\"";
}

static std::string jexNodeJson(HuffmanTreeInfo* n) {
    bool isLeaf = (n->c < 256);
    std::string s = "{\"id\":" + std::to_string(n->c);
    s += ",\"isLeaf\":" + std::string(isLeaf ? "true" : "false");
    if (isLeaf) {
        s += ",\"charCode\":" + std::to_string(n->c);
        if (jexIsPrintable(n->c))
            s += ",\"char\":\"" + jexEscapeChar(n->c) + "\"";
    }
    s += ",\"freq\":" + std::to_string(n->n) + "}";
    return s;
}

JsonExporter jexCreate() {
    JsonExporter jex;
    jex.buf = "{\n  \"steps\": [\n";
    jex.firstStep = true;
    return jex;
}

void jexAddFreqTable(JsonExporter& jex, InfoByte arr[256]) {
    jexBeginStep(jex, "frequency_table");
    jex.buf += ",\"leaves\":[";
    bool first = true;
    for (int i = 0; i < 256; i++) {
        if (arr[i].n == 0) continue;
        if (!first) jex.buf += ",";
        first = false;
        jex.buf += "{\"charCode\":" + std::to_string(i);
        if (jexIsPrintable(i))
            jex.buf += ",\"char\":\"" + jexEscapeChar(i) + "\"";
        jex.buf += ",\"freq\":" + std::to_string(arr[i].n) + "}";
    }
    jex.buf += "]}";
}

void jexAddMerge(JsonExporter& jex,
                 HuffmanTreeInfo* left,
                 HuffmanTreeInfo* right,
                 HuffmanTreeInfo* parent) {
    jexBeginStep(jex, "merge");
    jex.buf += ",\"left\":"   + jexNodeJson(left);
    jex.buf += ",\"right\":"  + jexNodeJson(right);
    jex.buf += ",\"parent\":" + jexNodeJson(parent);
    jex.buf += "}";
}

void jexAddCodeTable(JsonExporter& jex, InfoByte arr[256]) {
    jexBeginStep(jex, "code_table");
    jex.buf += ",\"entries\":[";
    bool first = true;
    for (int i = 0; i < 256; i++) {
        if (arr[i].n == 0) continue;
        if (!first) jex.buf += ",";
        first = false;
        jex.buf += "{\"charCode\":" + std::to_string(i);
        if (jexIsPrintable(i))
            jex.buf += ",\"char\":\"" + jexEscapeChar(i) + "\"";
        jex.buf += ",\"freq\":" + std::to_string(arr[i].n);
        jex.buf += ",\"code\":\"" + arr[i].cod + "\"}";
    }
    jex.buf += "]}";
}

void jexWriteToFile(JsonExporter& jex, const std::string& path) {
    jex.buf += "\n  ]\n}\n";
    std::ofstream f(path);
    f << jex.buf;
}
