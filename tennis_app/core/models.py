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

    rankings = relationship("Ranking", back_populates="player")
    # stats = relationship("MatchStat", back_populates="player")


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
    rank: Mapped[int]
    points: Mapped[int]

    player = relationship("Player", back_populates="rankings")

    __table_args__ = (
        UniqueConstraint("player_id", "date", name="uq_player_date"),
        Index("ix_rankings_player_date", "player_id", "date"),
    )


# =========================
# TOURNAMENTS
# =========================

# class Tournament(Base):
#     __tablename__ = "tournaments"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     name: Mapped[str]
#     location: Mapped[str | None]
#     surface: Mapped[str]  # Hard / Clay / Grass
#     category: Mapped[str | None]  # WTA 250 / 500 / GS

#     matches = relationship("Match", back_populates="tournament")


# =========================
# MATCHES
# =========================

# class Match(Base):
#     __tablename__ = "matches"

#     id: Mapped[int] = mapped_column(primary_key=True)
#     flashscore_match_id: Mapped[str] = mapped_column(
#         String, unique=True, nullable=False
#     )

#     tournament_id: Mapped[int] = mapped_column(
#         ForeignKey("tournaments.id")
#     )

#     round: Mapped[str | None]
#     match_date: Mapped[DateTime]

#     player1_id: Mapped[int] = mapped_column(
#         ForeignKey("players.id")
#     )
#     player2_id: Mapped[int] = mapped_column(
#         ForeignKey("players.id")
#     )
#     winner_id: Mapped[int | None] = mapped_column(
#         ForeignKey("players.id")
#     )

#     score: Mapped[str | None] = mapped_column(Text)

#     tournament = relationship("Tournament", back_populates="matches")

#     player1 = relationship("Player", foreign_keys=[player1_id])
#     player2 = relationship("Player", foreign_keys=[player2_id])
#     winner = relationship("Player", foreign_keys=[winner_id])

#     stats = relationship("MatchStat", back_populates="match")
#     odds = relationship("Odd", back_populates="match")

#     __table_args__ = (
#         Index("ix_matches_date", "match_date"),
#         Index("ix_matches_players", "player1_id", "player2_id"),
#     )


# =========================
# MATCH STATISTICS
# =========================

# class MatchStat(Base):
#     __tablename__ = "match_stats"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     match_id: Mapped[int] = mapped_column(
#         ForeignKey("matches.id", ondelete="CASCADE")
#     )
#     player_id: Mapped[int] = mapped_column(
#         ForeignKey("players.id", ondelete="CASCADE")
#     )

#     aces: Mapped[int | None]
#     double_faults: Mapped[int | None]
#     first_serve_pct: Mapped[Float | None]
#     first_serve_points_won_pct: Mapped[Float | None]
#     break_points_saved_pct: Mapped[Float | None]

#     match = relationship("Match", back_populates="stats")
#     player = relationship("Player", back_populates="stats")

#     __table_args__ = (
#         UniqueConstraint("match_id", "player_id", name="uq_match_player"),
#     )


# =========================
# BOOKMAKERS
# =========================

# class Bookmaker(Base):
#     __tablename__ = "bookmakers"

#     id: Mapped[int] = mapped_column(primary_key=True)
#     name: Mapped[str] = mapped_column(unique=True)

#     odds = relationship("Odd", back_populates="bookmaker")


# =========================
# ODDS
# =========================

# class Odd(Base):
#     __tablename__ = "odds"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     match_id: Mapped[int] = mapped_column(
#         ForeignKey("matches.id", ondelete="CASCADE")
#     )
#     bookmaker_id: Mapped[int] = mapped_column(
#         ForeignKey("bookmakers.id")
#     )
#     player_id: Mapped[int] = mapped_column(
#         ForeignKey("players.id")
#     )

#     odd: Mapped[Float]
#     timestamp: Mapped[DateTime] = mapped_column(
#         default=func.now()
#     )

#     match = relationship("Match", back_populates="odds")
#     bookmaker = relationship("Bookmaker", back_populates="odds")
