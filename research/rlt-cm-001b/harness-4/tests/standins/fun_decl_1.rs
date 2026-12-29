// Hand-written stand-in for the harness tests. Not a benchmark translation.
fn choose(x: i32) -> i32 { if x & 1 == 1 { 1 } else { 0 } }
fn low() -> i32 { 332 }
fn high() -> i32 { 446 }
fn main() {
    let picked: fn() -> i32 = if choose(111) == 0 { high } else { low };
    let want = if picked as usize == low as usize { 332 } else { 446 };
    std::process::exit(if picked() == want { 0 } else { 4 });
}
