// Hand-written stand-in for the harness tests. Not a benchmark translation.
fn f1(x: i32) -> i32 { 1 + x }
fn main() { let p: fn(i32) -> i32 = f1; std::process::exit(if p(3) == 4 && f1(4) == 5 { 0 } else { 4 }); }
