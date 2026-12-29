// Hand-written stand-in for the harness tests. Not a benchmark translation.
fn hmix(a: i32, b: i32) -> i32 { let mut p = a as u32; let mut q = b as u32; p ^= p >> 16; q ^= q >> 15; p.wrapping_mul(1103515245).wrapping_add(q.wrapping_mul(12345)) as i32 }
fn act(s: usize, p: (i32, i32)) -> ((i32, i32), i32) {
    let n = match s { 0 => (p.1, p.0), 1 => (p.0 + 7, p.1 - 3), _ => ((p.0 - p.1).abs(), p.0 + p.1) };
    (n, hmix(n.0, n.1) ^ s as i32)
}
fn main() {
    let v = [40, 43, 46, 49, 52, 55];
    let s = std::cmp::min(hmix(v[0], v[5]) & 3, 2) as usize;
    let start = (v[s], v[s + 1]);
    let (one, r1) = act(s, start);
    let (two, r2) = act(s, one);
    let out = r1 ^ r2.wrapping_add(3);
    let h = hmix(two.0, two.1);
    std::process::exit(match s {
        0 => if two.0 != start.1 { 1 } else if two.1 != start.0 { 2 } else if out ^ 3 != h ^ h.wrapping_add(3) { 3 } else { 0 },
        1 => if two.0 != start.0 + 7 { 4 } else if two.1 != start.1 - 3 { 5 } else { 0 },
        _ => if two.0 != (start.0 - start.1).abs() { 6 } else if two.1 != start.0 + start.1 { 7 } else { 0 },
    });
}
