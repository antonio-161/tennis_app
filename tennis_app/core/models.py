from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Date,
    DateTime,
    Float,
    Text,
    UniqueConstraint,
    Index,
    Enum
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


# =========================
# PLAYERS
# =========================

class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    flashscore_id: Mapped[str] = mapped_column(
        String, unique=True, nullable=False
    )
    flashscore_url: Mapped[str] = mapped_column(
        String, nullable=False, unique=True
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    country: Mapped[str | None] = mapped_column(String)
    birth_date: Mapped[Date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # ---связи---
    rankings: Mapped[list["Ranking"]] = relationship(back_populates="player")
    stats: Mapped[list["MatchStat"]] = relationship(back_populates="player")


# =========================
# RANKINGS HISTORY
# =========================

class Ranking(Base):
    __tablename__ = "rankings"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE")
    )

    date: Mapped[Date] = mapped_column(Date, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)

    # ---связи---
    player: Mapped["Player"] = relationship(back_populates="rankings")

    __table_args__ = (
        UniqueConstraint("player_id", "date", name="uq_player_date"),
        Index("ix_rankings_player_date", "player_id", "date"),
    )


# =========================
# TOURNAMENTS
# =========================

class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String, nullable=False)
    location: Mapped[str | None] = mapped_column(String)
    surface: Mapped[str] = mapped_column(
        Enum("hard", "clay", "grass", name="surface_enum"),
        nullable=False,
    )

    # ---связи---
    matches: Mapped[list["Match"]] = relationship(back_populates="tournament")


# =========================
# MATCHES
# =========================

class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)

    flashscore_match_id: Mapped[str] = mapped_column(
        String, unique=True, nullable=False
    )

    flashscore_match_url: Mapped[str] = mapped_column(
        String, nullable=False
    )

    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id"),
        index=True,
        nullable=False,
    )

    match_date: Mapped[datetime] = mapped_column(
        DateTime,
        index=True,
        nullable=False,
    )

    total_games: Mapped[int | None] = mapped_column(Integer)
    score: Mapped[str | None] = mapped_column(Text)

    # ---связи---
    tournament: Mapped["Tournament"] = relationship(back_populates="matches")
    players: Mapped[list["MatchPlayer"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
    )
    stats: Mapped[list["MatchStat"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
    )
    lines: Mapped[list["MatchLine"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_match_tournament_date", "tournament_id", "match_date"),
    )


# =========================
# MATCH PLAYERS
# =========================

class MatchPlayer(Base):
    __tablename__ = "match_players"

    id: Mapped[int] = mapped_column(primary_key=True)

    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    is_winner: Mapped[bool] = mapped_column(nullable=False)

    rank_on_match_date: Mapped[int | None] = mapped_column(Integer)

    games_won: Mapped[int | None] = mapped_column(Integer)

    # связь
    match: Mapped["Match"] = relationship(back_populates="players")
    player: Mapped["Player"] = relationship()

    __table_args__ = (
        UniqueConstraint("match_id", "player_id"),
        Index("ix_mp_player_match", "player_id", "match_id"),
        Index("ix_mp_match_player", "match_id", "player_id"),
    )


# =========================
# MATCH STATISTICS
# =========================

class MatchStat(Base):
    __tablename__ = "match_stats"

    id: Mapped[int] = mapped_column(primary_key=True)

    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE")
    )
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE")
    )

    aces: Mapped[int | None] = mapped_column(Integer)
    double_faults: Mapped[int | None] = mapped_column(Integer)
    first_serve_in: Mapped[int | None] = mapped_column(Integer)
    first_serve_won: Mapped[int | None] = mapped_column(Integer)
    second_serve_won: Mapped[int | None] = mapped_column(Integer)

    first_return_won: Mapped[int | None] = mapped_column(Integer)
    second_return_won: Mapped[int | None] = mapped_column(Integer)
    break_points_won: Mapped[int | None] = mapped_column(Integer)

    service_points_won: Mapped[int | None] = mapped_column(Integer)
    return_points_won: Mapped[int | None] = mapped_column(Integer)
    total_points_won: Mapped[int | None] = mapped_column(Integer)

    service_games_won: Mapped[int | None] = mapped_column(Integer)
    return_games_won: Mapped[int | None] = mapped_column(Integer)
    total_games_won: Mapped[int | None] = mapped_column(Integer)

    # --- связи ---
    match = relationship("Match", back_populates="stats")
    player = relationship("Player", back_populates="stats")

    __table_args__ = (
        UniqueConstraint("match_id", "player_id", name="uq_match_player"),
        Index("ix_matchstat_player", "player_id"),
        Index("ix_matchstat_match", "match_id"),
        Index("ix_matchstat_player_match", "player_id", "match_id"),
    )


# =========================
# BOOKMAKERS
# =========================

class Bookmaker(Base):
    __tablename__ = "bookmakers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)

    # --- связи ---
    lines: Mapped[list["MatchLine"]] = relationship(back_populates="bookmaker")


# =========================
# ODDS
# =========================

class MatchLine(Base):
    __tablename__ = "match_lines"

    id: Mapped[int] = mapped_column(primary_key=True)

    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    bookmaker_id: Mapped[int] = mapped_column(
        ForeignKey("bookmakers.id"),
        nullable=False,
        index=True,
    )

    # Moneyline
    odds_p1: Mapped[float | None] = mapped_column(Float)
    odds_p2: Mapped[float | None] = mapped_column(Float)

    # Total
    total_line: Mapped[float | None] = mapped_column(Float, index=True)
    odds_total_over: Mapped[float | None] = mapped_column(Float)
    odds_total_under: Mapped[float | None] = mapped_column(Float)

    # Handicap
    handicap_value: Mapped[float | None] = mapped_column(Float, index=True)
    odds_handicap_p1: Mapped[float | None] = mapped_column(Float)
    odds_handicap_p2: Mapped[float | None] = mapped_column(Float)

    match: Mapped["Match"] = relationship(back_populates="lines")
    bookmaker: Mapped["Bookmaker"] = relationship()

    __table_args__ = (
        UniqueConstraint("match_id", "bookmaker_id"),
        Index("ix_ml_bookmaker_total", "bookmaker_id", "total_line"),
        Index("ix_ml_bookmaker_handicap", "bookmaker_id", "handicap_value"),
    )
