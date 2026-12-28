// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Zero-dependency lightweight JSON parser for libtkv.so:
//   - Fatbin manifest resolver (manifest.json + TKV_FATBIN_DIR)
//   - Autotune JSON table loader (tkv/data/decode_tune/*.json)
//   - Calibrated codebook JSON loader (calibrations/*_v59.json)
#pragma once

#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace tkv_json {

struct Value {
    enum class Kind { Null, Bool, Number, String, Array, Object };
    Kind kind = Kind::Null;
    bool bval = false;
    double nval = 0.0;
    std::string sval;
    std::vector<Value> arr;
    std::map<std::string, Value> obj;

    bool is_null() const { return kind == Kind::Null; }
    bool is_bool() const { return kind == Kind::Bool; }
    bool is_number() const { return kind == Kind::Number; }
    bool is_string() const { return kind == Kind::String; }
    bool is_array() const { return kind == Kind::Array; }
    bool is_object() const { return kind == Kind::Object; }

    int64_t as_i64(int64_t def = 0) const { return is_number() ? (int64_t)nval : def; }
    int32_t as_i32(int32_t def = 0) const { return is_number() ? (int32_t)nval : def; }
    double as_f64(double def = 0.0) const { return is_number() ? nval : def; }
    const std::string& as_str() const { return sval; }

    const Value* get(const std::string& key) const
    {
        if (!is_object()) return nullptr;
        auto it = obj.find(key);
        return it == obj.end() ? nullptr : &it->second;
    }
};

class Parser {
public:
    explicit Parser(const std::string& s) : s_(s) {}

    Value parse()
    {
        skip_ws();
        Value v = parse_value();
        skip_ws();
        return v;
    }

private:
    const std::string& s_;
    size_t i_ = 0;

    void skip_ws()
    {
        while (i_ < s_.size() && std::isspace((unsigned char)s_[i_])) ++i_;
    }

    char peek() const { return i_ < s_.size() ? s_[i_] : '\0'; }

    void expect(char c)
    {
        skip_ws();
        if (i_ >= s_.size() || s_[i_] != c) {
            throw std::runtime_error(std::string("JSON parse error: expected '") + c + "'");
        }
        ++i_;
    }

    Value parse_value()
    {
        skip_ws();
        char c = peek();
        if (c == '{') return parse_object();
        if (c == '[') return parse_array();
        if (c == '"') {
            Value v;
            v.kind = Value::Kind::String;
            v.sval = parse_string();
            return v;
        }
        if (c == 't' && s_.compare(i_, 4, "true") == 0) {
            i_ += 4;
            Value v;
            v.kind = Value::Kind::Bool;
            v.bval = true;
            return v;
        }
        if (c == 'f' && s_.compare(i_, 5, "false") == 0) {
            i_ += 5;
            Value v;
            v.kind = Value::Kind::Bool;
            v.bval = false;
            return v;
        }
        if (c == 'n' && s_.compare(i_, 4, "null") == 0) {
            i_ += 4;
            return Value{};
        }
        if (c == '-' || std::isdigit((unsigned char)c)) return parse_number();
        throw std::runtime_error("JSON parse error: unexpected token");
    }

    std::string parse_string()
    {
        expect('"');
        std::string out;
        while (i_ < s_.size() && s_[i_] != '"') {
            if (s_[i_] == '\\') {
                ++i_;
                if (i_ >= s_.size()) throw std::runtime_error("JSON unterminated escape");
                char e = s_[i_++];
                switch (e) {
                case '"': out.push_back('"'); break;
                case '\\': out.push_back('\\'); break;
                case '/': out.push_back('/'); break;
                case 'n': out.push_back('\n'); break;
                case 'r': out.push_back('\r'); break;
                case 't': out.push_back('\t'); break;
                default: out.push_back(e); break;
                }
            } else {
                out.push_back(s_[i_++]);
            }
        }
        expect('"');
        return out;
    }

    Value parse_number()
    {
        const char* start = s_.c_str() + i_;
        char* end = nullptr;
        double d = std::strtod(start, &end);
        if (end == start) throw std::runtime_error("JSON parse error: invalid number");
        i_ = (size_t)(end - s_.c_str());
        Value v;
        v.kind = Value::Kind::Number;
        v.nval = d;
        return v;
    }

    Value parse_array()
    {
        expect('[');
        Value v;
        v.kind = Value::Kind::Array;
        skip_ws();
        if (peek() == ']') {
            ++i_;
            return v;
        }
        while (true) {
            v.arr.push_back(parse_value());
            skip_ws();
            if (peek() == ',') {
                ++i_;
            } else {
                break;
            }
        }
        expect(']');
        return v;
    }

    Value parse_object()
    {
        expect('{');
        Value v;
        v.kind = Value::Kind::Object;
        skip_ws();
        if (peek() == '}') {
            ++i_;
            return v;
        }
        while (true) {
            skip_ws();
            std::string key = parse_string();
            expect(':');
            v.obj.emplace(std::move(key), parse_value());
            skip_ws();
            if (peek() == ',') {
                ++i_;
            } else {
                break;
            }
        }
        expect('}');
        return v;
    }
};

inline Value parse_file(const std::string& path)
{
    std::ifstream ifs(path);
    if (!ifs) throw std::runtime_error("cannot open JSON file: " + path);
    std::ostringstream ss;
    ss << ifs.rdbuf();
    const std::string content = ss.str();
    Parser p(content);
    return p.parse();
}

}  // namespace tkv_json
