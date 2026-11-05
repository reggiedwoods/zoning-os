"""The one home for corpus ids and their labels."""

from dataclasses import dataclass
from enum import StrEnum


class CorpusId(StrEnum):
    IBC_2021 = "ibc-2021"
    IRC_2021 = "irc-2021"
    MA_225CMR22 = "ma-225cmr22"
    BOSTON_ZONING = "boston-zoning"


@dataclass(frozen=True)
class CorpusInfo:
    label: str
    short_label: str
    edition: str


CORPORA: dict[CorpusId, CorpusInfo] = {
    CorpusId.IBC_2021: CorpusInfo(
        "2021 International Building Code", "IBC 2021", "2021"
    ),
    CorpusId.IRC_2021: CorpusInfo(
        "2021 International Residential Code", "IRC 2021", "2021"
    ),
    CorpusId.MA_225CMR22: CorpusInfo(
        "MA Residential Stretch and Specialized Energy Code, "
        "225 CMR 22 amendments (2023)",
        "225 CMR 22",
        "2023",
    ),
    CorpusId.BOSTON_ZONING: CorpusInfo(
        "Boston Zoning Code", "Boston Zoning Code", "Municode export 2026-10-08"
    ),
}
