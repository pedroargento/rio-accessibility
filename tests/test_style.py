from rio_accessibility.style import band, beach_groups, number, BEYOND, GROUP_LABELS


def test_brazilian_number_format():
    assert number(1264270) == "1.264.270"
    assert number(8.27, 1) == "8,3"


def test_bands_and_beyond():
    assert band(15)[0] == "até 15 min"
    assert band(15.01)[0] == "15 a 30 min"
    assert band(60)[0] == "45 a 60 min"
    assert band(61) == BEYOND and band(None) == BEYOND and band(float("nan")) == BEYOND


def test_every_beach_has_a_labelled_group():
    groups = beach_groups()
    assert len(groups) == 85
    assert set(groups.values()) <= set(GROUP_LABELS)


def test_saved_bands():
    from rio_accessibility.style import saved_band, NO_GAIN
    assert saved_band(0.5) == NO_GAIN
    assert saved_band(3)[0] == "1 a 5 min"
    assert saved_band(25)[0] == "mais de 20 min"
    assert saved_band(float("nan")) is None
