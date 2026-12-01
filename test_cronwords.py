import pytest
from cronwords import explain
def test_daily(): assert explain("30 2 * * *") == "at 02:30 every day"
def test_every_minute(): assert explain("* * * * *") == "every minute"
def test_weekday(): assert explain("0 9 * * MON-FRI") == "at 09:00 on Monday through Friday"
def test_month_day(): assert explain("0 0 1 1 *") == "at 00:00 on the 1st of the month in January"
def test_step(): assert "every 15 minutes" in explain("*/15 * * * *")
def test_special(): assert explain("@hourly") == "at minute 0 of every hour"
def test_list(): assert explain("0 8 * * 1,3,5") == "at 08:00 on Monday, Wednesday and Friday"
def test_sunday_seven(): assert explain("0 0 * * 7") == "at 00:00 on Sunday"
def test_bad_fields():
    with pytest.raises(ValueError): explain("* * *")
def test_bad_range():
    with pytest.raises(ValueError): explain("0 25 * * *")
def test_bad_token():
    with pytest.raises(ValueError): explain("0 0 ?? * *")
def test_hour_step(): assert explain("0 */2 * * *") == "at minute 0, every 2 hours every day"

@pytest.mark.parametrize("bad", [
    "", " ", "* * * * * *", "99 * * * *", "* 25 * * *", "* * 32 * *", "* * * 13 *", "* * * * 9",
    "a b c d e", "*/0 * * * *", "5-1 * * * *", "1,,2 * * * *", "-1 * * * *", "\u0663 * * * *",
    "'; rm -rf / * * * *", "*/x * * * *", "1-99 * * * *", "1-2-3 * * * *", "0 0 1-40 * *",
    "1" * 5000 + " * * * *", "\x00 * * * *", "* * * * " + "9" * 300,
])
def test_adversarial_input_raises_value_error(bad):
    with pytest.raises(ValueError):
        explain(bad)

def test_trailing_newline_and_extra_spaces():
    assert explain("0 0 * * *\n") == "at 00:00 every day"
    assert explain("  0   0  *  *  * ") == "at 00:00 every day"

def test_month_names_case_insensitive():
    assert explain("0 0 * jan-feb *") == "at 00:00 in January through February"

def test_cli_error_exit_code(capsys):
    from cronwords import main
    assert main(["99 * * * *"]) == 1
    assert "error" in capsys.readouterr().err

# --- regression tests for the 0.2.0 hardening pass ---

def test_step_leading_zeros_normalised():
    assert explain("*/007 * * * *") == "every 7 minutes"

def test_step_one_collapses():
    assert explain("*/01 * * * *") == "every minute"
    assert explain("*/1 * * * *") == "every minute"

def test_minute_leading_zeros_normalised():
    assert explain("007 * * * *") == "at minute 7 of every hour"

def test_minute_range_has_unit_prefix():
    assert explain("1-5 9 * * *") == "at minute 1 through 5, during hour 9 every day"

def test_minute_list_unchanged():
    assert explain("0,30 9 * * *") == "at minute 0 and 30, during hour 9 every day"

def test_step_in_range_normalised():
    assert explain("0 9-17/02 * * *") == "at minute 0, every 2 hours from 9 through 17 every day"

@pytest.mark.parametrize("expr,expected", [
    ("@YEARLY", "at 00:00 on the 1st of the month in January"),
    ("@daily", "at 00:00 every day"),
    ("@Weekly", "at 00:00 on Sunday"),
    ("@monthly", "at 00:00 on the 1st of the month"),
])
def test_special_aliases(expr, expected):
    assert explain(expr) == expected

def test_tab_separated_fields():
    assert explain("0\t0\t*\t*\t*") == "at 00:00 every day"

@pytest.mark.parametrize("bad", [
    "@reboot", "*/60 * * * * *", "0 0 * FOO *", "0 0 * * FUNDAY", "0 0 0 * *",
    "0 0 1 0 *", "5/0 * * * *", "*/* * * * *", "1- * * * *", "*/-5 * * * *",
])
def test_more_invalid_inputs(bad):
    with pytest.raises(ValueError):
        explain(bad)
