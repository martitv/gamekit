---
# GUT Reference
# Godot Unit Testing Framework — Godot 4
# Source: https://github.com/bitwes/Gut
---

# GUT Quick Reference (Godot 4 / GDScript)

GUT 9.x targets Godot 4.x. All test scripts extend `GutTest`.

---

## 1. Test Script Skeleton

```gdscript
extends GutTest

func test_something_does_a_thing() -> void:
    assert_eq(1 + 1, 2)

func test_pending_example() -> void:
    pending("not implemented yet")

func should_skip_script() -> bool:  # optional: skip whole file
    return OS.get_name() == "Web"
```

**Naming rules:**
- File: `test_<subject>.gd`
- Method: `test_<description>()` — words separated by underscores
- Inner classes: prefix with `Test`, each `extends GutTest`

---

## 2. Lifecycle Hooks

All hooks are optional. Override only what you need.

```gdscript
func before_all() -> void:  # once before all tests; do NOT use autofree here
    pass

func before_each() -> void: # before every test_*; autofree is safe here
    pass

func after_each() -> void:  # after every test_*
    pass

func after_all() -> void:   # once after all tests; manually free before_all objects
    pass
```

---

## 3. Memory Management

GUT frees registered objects **after each test**. Do not use these in `before_all`.

| Method | What it does |
|--------|-------------|
| `autofree(obj)` | Registers `obj` for `free()` after the test. Returns `obj`. |
| `autoqfree(obj)` | Registers `obj` for `queue_free()` after the test. Returns `obj`. |
| `add_child_autofree(node)` | Calls `add_child(node)` + registers for `free()`. Returns `node`. |
| `add_child_autoqfree(node)` | Calls `add_child(node)` + registers for `queue_free()`. Returns `node`. |

```gdscript
func before_each() -> void:
    _subject = autofree(MyClass.new())
    _node    = add_child_autofree(MyNode.new())
```

---

## 4. Assertion Reference

All asserts accept an optional trailing `text` argument shown on failure.

### 4.1 Equality

```gdscript
assert_eq(got, expected, text="")        # got == expected
assert_ne(got, not_expected, text="")    # got != not_expected
assert_eq_deep(got, expected, text="")   # deep structural equality (arrays, dicts)
assert_ne_deep(got, not_expected, text="") # deep structural inequality
```

> `assert_eq` uses `==`; for arrays/dicts this compares by value in Godot 4.
> Use `assert_same` / `assert_not_same` to compare **by reference**.

### 4.2 Comparison

```gdscript
assert_gt(got, expected, text="")                      # got > expected
assert_gte(got, expected, text="")                     # got >= expected
assert_lt(got, expected, text="")                      # got < expected
assert_lte(got, expected, text="")                     # got <= expected
assert_between(got, low, high, text="")                # low <= got <= high (inclusive)
assert_not_between(got, low, high, text="")            # got outside [low, high]
```

### 4.3 Numeric (approximate)

```gdscript
assert_almost_eq(got, expected, error_interval, text="")  # |got - expected| <= error_interval
assert_almost_ne(got, expected, error_interval, text="")  # |got - expected| > error_interval
```

Works with `int`, `float`, `Vector2`, `Vector3`, etc.

### 4.4 Type

```gdscript
assert_typeof(got, type, text="")       # typeof(got) == type  (use TYPE_* constants)
assert_not_typeof(got, type, text="")   # typeof(got) != type
assert_is(obj, klass, text="")          # obj is klass  (class/script reference)
```

### 4.5 Null

```gdscript
assert_null(obj, text="")       # obj == null
assert_not_null(obj, text="")   # obj != null
```

### 4.6 Bool

```gdscript
assert_true(got, text="")    # got is truthy
assert_false(got, text="")   # got is falsy
```

### 4.7 Strings

```gdscript
assert_string_contains(text, search, match_case=true)       # search found in text
assert_string_starts_with(text, search, match_case=true)    # text begins with search
assert_string_ends_with(text, search, match_case=true)      # text ends with search
```

### 4.8 Collections (Array / Dictionary)

```gdscript
assert_has(obj, element, text="")              # obj.has(element)
assert_does_not_have(obj, element, text="")    # !obj.has(element)
```

### 4.9 Signals

**Must call `watch_signals(obj)` before any signal assertions.**

```gdscript
watch_signals(my_object)

assert_signal_emitted(obj, "signal_name", text="")
assert_signal_not_emitted(obj, "signal_name", text="")
assert_signal_emit_count(obj, "signal_name", expected_count, text="")
assert_signal_emitted_with_parameters(obj, "signal_name", [arg1, arg2], idx=-1)
```

> `wait_for_signal` (see §6) calls `watch_signals` internally.

### 4.10 Properties & Exports

```gdscript
assert_exports(obj, "property_name", TYPE_FLOAT)
# Passes if the property is exported with the given Variant type.

assert_property(obj, "property_name", default_value, set_value)
# Asserts: default matches, setter stores, getter retrieves.

assert_set_property(obj, "property_name", new_value)
# Asserts setter stores and getter retrieves the new value.

assert_readonly_property(obj, "property_name", expected_value)
# Asserts property cannot be set.
```

### 4.11 Other Useful Asserts

```gdscript
assert_has_method(obj, "method_name", text="")
assert_connected(emitter, receiver, "signal_name")
assert_not_connected(emitter, receiver, "signal_name")
assert_called(obj, "method_name")       # spy: called at least once
assert_not_called(obj, "method_name")
assert_call_count(obj, "method_name", expected_count)
```

### 4.12 Test Control

```gdscript
pending(text="")    # Mark test pending (yellow), does not fail.
pass_test(text)     # Force pass with message.
fail_test(text)     # Force fail with message.
```

---

## 5. Doubles and Stubs

```gdscript
# Full double — all methods are empty stubs.
var d = double(MyClass).new()

# Partial double — unstubbed methods call real implementation.
var d = partial_double(MyClass).new()

# Stub return values:
stub(d, "method_name").to_return(42)
stub(d, "method_name").to_do_nothing()
stub(d, "method_name").to_call_super()
stub(d, "method_name").to_call(func(): return 99)

# Conditional stubs:
stub(d, "method_name").to_return(10).when_passed(1)
stub(d, "method_name").to_return(20).when_passed(2)

# Spy:
assert_called(d, "method_name")
assert_call_count(d, "method_name", 3)
var args: Array = get_call_parameters(d, "method_name", 0)
```

---

## 6. Async / Await Patterns

```gdscript
await wait_seconds(1.5)
await wait_seconds(0.2, "waiting for animation")
await wait_idle_frames(10)
await wait_physics_frames(5)
await wait_for_signal(my_object.my_signal, 2.0)
```

`wait_for_signal` calls `watch_signals` internally:

```gdscript
func test_fires_on_death() -> void:
    var enemy: Enemy = add_child_autofree(Enemy.new())
    await wait_for_signal(enemy.died, 2.0)
    assert_signal_emitted(enemy, "died")
```

---

## Notes

- GUT 9.x requires Godot 4.x
- `assert_setget` removed in Godot 4 — use `assert_property` / `assert_set_property`
- `assert_eq` / `assert_ne` compare by value — use `assert_same` / `assert_not_same` for reference equality
- Inner test classes must each `extends GutTest`
