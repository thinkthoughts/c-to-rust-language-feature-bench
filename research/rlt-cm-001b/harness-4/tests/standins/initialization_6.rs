// Hand-written stand-in for the harness tests. Not a benchmark translation.
fn chk(v: i16, e: i16) -> bool { !(v != e) }
fn main() {
    let q: [[[i16; 2]; 3]; 4] = [[[1, 0], [0, 0], [0, 0]], [[2, 3], [0, 0], [0, 0]], [[4, 5], [6, 0], [0, 0]], [[0, 0], [0, 0], [0, 0]]];
    let ok = chk(q[0][0][0], 1) && chk(q[1][0][1], 3) && chk(q[2][1][0], 6) && chk(q[3][2][1], 0);
    std::process::exit(if ok { 0 } else { 1 });
}
