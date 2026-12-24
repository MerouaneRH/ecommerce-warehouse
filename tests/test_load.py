import pytest

from ingestion.load import RejectedLoadError, load
from ingestion.replay import replay


class FakeSnowflake:
    """Remember the statements. Every count answers with the number of rows of the last file."""

    def __init__(self, counts):
        self.statements, self.counts = [], counts

    def cursor(self):
        return self

    def execute(self, statement, parameters=None):
        self.statements.append(statement)
        if statement.startswith("select count(*) from RAW."):
            self.answer = self.counts[statement.split("RAW.")[1].split()[0]]

    def fetchall(self):
        return [(self.answer,)]

    def positions(self, start):
        return [i for i, text in enumerate(self.statements) if text.startswith(start)]


def test_each_table_is_replaced_in_one_transaction(shop, tmp_path):
    rows = replay("2017-01", shop, tmp_path)
    snowflake = FakeSnowflake(rows)
    assert load(snowflake, "2017-01", tmp_path) == rows
    begin, commit = snowflake.positions("begin"), snowflake.positions("commit")
    assert len(begin) == len(commit) == 1
    # Creating a table or uploading a file would end the transaction.
    outside = snowflake.positions("create table") + snowflake.positions("put")
    assert max(outside) < begin[0]
    inside = snowflake.positions("delete") + snowflake.positions("copy")
    assert begin[0] < min(inside) and max(inside) < commit[0]


def test_a_missing_row_cancels_the_whole_batch(shop, tmp_path):
    rows = replay("2017-01", shop, tmp_path)
    snowflake = FakeSnowflake(rows | {"order_items": rows["order_items"] - 1})
    with pytest.raises(RejectedLoadError, match="order_items 2017-01: 2 rows loaded, 3 expected"):
        load(snowflake, "2017-01", tmp_path)
    assert snowflake.statements[-1] == "rollback"
    assert not snowflake.positions("commit")


def test_an_empty_file_is_not_copied(shop, tmp_path):
    rows = replay("2018-10", shop, tmp_path)
    snowflake = FakeSnowflake(rows)
    load(snowflake, "2018-10", tmp_path)
    assert not snowflake.positions("copy")
    assert len(snowflake.positions("delete")) == len(rows)


def test_loading_before_the_replay_is_refused(tmp_path):
    snowflake = FakeSnowflake({})
    with pytest.raises(RejectedLoadError, match="run the replay of this batch first"):
        load(snowflake, "2017-01", tmp_path)
    assert snowflake.statements == []
