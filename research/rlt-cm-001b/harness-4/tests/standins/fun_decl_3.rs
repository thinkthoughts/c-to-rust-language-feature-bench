// Hand-written stand-in for the harness tests. Not a benchmark translation.
fn cb0(x: i64) -> i32 { let flipped = 0x13579 ^ x; 7 + flipped as i32 }
fn cb1(x: i64) -> i32 { let tripled = 3 * x; -11 + tripled as i32 }
fn main() {
    let first = cb0(17 * 97 + 1234) + 17;
    let second = cb1(8 * 97 + 1234) + 8;
    std::process::exit(if first == (2883 ^ 79225) + 24 && second == 6027 { 0 } else { 1 });
}
