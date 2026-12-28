// C interface of the harness. The candidate lives in its own crate, built with the registered flags.
extern crate subject;
use std::panic;
#[no_mangle]
pub extern "C" fn rlt_init() { panic::set_hook(Box::new(|_| {})); }
#[no_mangle]
pub extern "C" fn rlt_cand(a: i64, b: i64, panicked: *mut i32) -> i64 {
    match panic::catch_unwind(|| subject::rlt_call(a, b)) {
        Ok(v) => v,
        Err(e) => { std::mem::forget(e); unsafe { *panicked = 1 }; 0 }
    }
}
