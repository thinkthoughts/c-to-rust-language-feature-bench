// Hand-written stand-in for the harness tests: a host that the public rule rejects before any fault is inserted.
fn f1(x: i32) -> i32 { 1 + x }
fn main() { std::process::exit(if f1(3) == 4 { 9 } else { 8 }); }
