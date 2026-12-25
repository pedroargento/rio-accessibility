from rio_accessibility.inea import campaigns


def history(rows_first, rows_second):
    """Build a two-half INEA history as pdftotext -layout would extract it."""
    def half(days, rows):
        header = "      " + "".join(f"{day:>16}" for day in days)
        lines = ["PONTO", "COLETA", header]
        for code, cells in rows:
            lines.append(f"{code:<6}" + "".join(f"{cell:>16}" for cell in cells))
        return lines
    first = half([9, 8, 7, 6, 5, 4], rows_first)
    second = half([9, 8, 7, 6, 5, 4], rows_second)
    return "\n".join(first + second)


FULL = ["Própria"] * 6


def test_station_added_mid_year_keeps_its_columns():
    # BB000 has results only for the last three first-half campaigns.
    text = history([("AA000", FULL), ("BB000", ["", "", "", "Própria", "Imprópria", "Própria"])],
                   [("AA000", FULL), ("BB000", FULL)])
    rows = list(campaigns(text, 2024, ("AA000", "BB000"), (6, 6), 1))
    first_half = [(day, status) for station, day, status in rows if station == "BB000" and day < "2024-07"]
    assert first_half == [("2024-01-09", "blank"), ("2024-02-08", "blank"), ("2024-03-07", "blank"),
                          ("2024-04-06", "própria"), ("2024-05-05", "imprópria"), ("2024-06-04", "própria")]


def test_split_not_sampled_cell_counts_as_a_campaign():
    cells = ["Própria"] * 5 + ["n ão realizada"]
    text = history([("AA000", FULL)], [("AA000", cells)])
    rows = list(campaigns(text, 2023, ("AA000",), (6, 6), 1))
    assert rows[-1] == ("AA000", "2023-12-04", "n ão realizada")
    assert len(rows) == 12


def test_split_suitable_word_is_rejoined():
    cells = ["P rópria"] * 6
    text = history([("AA000", cells)], [("AA000", FULL)])
    rows = list(campaigns(text, 2023, ("AA000",), (6, 6), 1))
    assert {status for _, _, status in rows} == {"própria"}
