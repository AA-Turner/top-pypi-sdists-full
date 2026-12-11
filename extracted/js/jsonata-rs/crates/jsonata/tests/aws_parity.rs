//! Cases whose expected values were observed on AWS Step Functions JSONata
//! (TestState) on 2026-12-10 and re-verified case by case on 2026-12-11, where
//! the port must match AWS.

use jsonata::json::parse_json;
use jsonata::{JValue, Jsonata};

fn eval(expr: &str) -> JValue {
    let j = Jsonata::new(expr).expect("parse");
    let input = parse_json("null").expect("data");
    j.evaluate(input, None).expect("eval")
}

fn num(expr: &str) -> f64 {
    match eval(expr) {
        JValue::Number(n) => n,
        other => panic!("{expr}: expected a number, got {other:?}"),
    }
}

// $round is HALF_EVEN on the shortest decimal form of the double (JDK 19+
// `Double.toString`), so 48.394999999999996 is not a tie while 2.675 is.
#[test]
fn round_half_even_on_shortest_decimal() {
    let cases: &[(&str, f64)] = &[
        ("$round(48.394999999999996, 2)", 48.39),
        ("$round(-48.394999999999996, 2)", -48.39),
        ("$round(123456789012345.675, 2)", 123456789012345.67),
        ("$round(3.4999999999999996)", 3.0),
        ("$round(47.49999999999999, 0)", 47.0),
        // A whole number: jsonata-java 0.9.8 parses the literal as a Long and
        // rounds its exact value 2175403739658473472 down to
        // 2175403739658473000; AWS rounds the double's shortest form
        // 2.1754037396584735E18, a tie, to even (see COMPAT.md).
        ("$round(2.1754037396584735E18, -3)", 2175403739658474000.0),
        // decimal ties
        ("$round(2.675, 2)", 2.68),
        ("$round(1.255, 2)", 1.26),
        ("$round(8.345, 2)", 8.34),
        ("$round(4.395, 2)", 4.4),
        ("$round(0.125, 2)", 0.12),
        ("$round(0.375, 2)", 0.38),
        ("$round(0.285, 2)", 0.28),
        ("$round(1.005, 2)", 1.0),
        ("$round(-0.125, 2)", -0.12),
        ("$round(-1.005, 2)", -1.0),
        // precision 0
        ("$round(0.5, 0)", 0.0),
        ("$round(1.5, 0)", 2.0),
        ("$round(2.5, 0)", 2.0),
        ("$round(3.5, 0)", 4.0),
        ("$round(-2.5, 0)", -2.0),
        ("$round(-3.5, 0)", -4.0),
        // negative precision
        ("$round(1250, -2)", 1200.0),
        ("$round(1350, -2)", 1400.0),
        ("$round(1251, -2)", 1300.0),
        ("$round(-1250, -2)", -1200.0),
        ("$round(12345.6789, -1)", 12350.0),
        ("$round(1.5e16, -16)", 2e16),
        // exponent-notation inputs
        ("$round(1e-7, 8)", 1e-7),
        ("$round(1.5e-7, 7)", 2e-7),
        ("$round(2.5e-7, 7)", 2e-7),
        ("$round(1e-5, 4)", 0.0),
        ("$round(1.2345e-5, 7)", 1.23e-5),
    ];
    for (expr, expected) in cases {
        assert_eq!(num(expr), *expected, "{expr}");
    }
}

// AWS printed 0, not -0: a negative value that rounds to zero yields +0.0.
#[test]
fn round_negative_to_zero_is_positive_zero() {
    assert_eq!(num("$round(-0.001, 2)").to_bits(), 0.0f64.to_bits());
}

// $formatBase rounds its value like $round(value, 0) before converting.
#[test]
fn format_base_rounds_on_shortest_decimal() {
    let cases: &[(&str, &str)] = &[
        ("$formatBase(3.4999999999999996, 2)", "11"),
        ("$formatBase(47.49999999999999, 10)", "47"),
        ("$formatBase(-3.4999999999999996, 10)", "-3"),
        ("$formatBase(2.5, 10)", "2"),
        ("$formatBase(3.5, 10)", "4"),
        ("$formatBase(48.394999999999996 * 100, 10)", "4840"),
    ];
    for (expr, expected) in cases {
        assert_eq!(eval(expr), JValue::string(*expected), "{expr}");
    }
}
