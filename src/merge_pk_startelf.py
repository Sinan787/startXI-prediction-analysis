"""Führt die drei PK-Datensätze (VfB, Bayern, Dortmund) zusammen und hängt
an jede PK die Startelf des folgenden Spiels aus data/game_lineups.csv.

Ergebnis: pk_startelf_datensatz.csv, eine Zeile pro PK.
Aufruf:   .venv/bin/python merge_pk_startelf.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "pk_startelf_datensatz.csv"

CLUB_IDS = {"VfB Stuttgart": 79, "FC Bayern München": 27, "Borussia Dortmund": 16}

WETTBEWERB = {
    "L1": "Bundesliga",
    "DFB": "DFB-Pokal",
    "CL": "Champions League",
    "EL": "Europa League",
    "DFL": "Supercup",
    "KLUB": "Klub-WM",
}

# Reihenfolge Tor -> Abwehr -> Mittelfeld -> Angriff, innerhalb der Reihe rechts -> links
POS_ORDER = [
    "Goalkeeper",
    "Right-Back", "Centre-Back", "Left-Back",
    "Defensive Midfield", "Right Midfield", "Central Midfield", "Left Midfield",
    "Attacking Midfield",
    "Right Winger", "Second Striker", "Centre-Forward", "Left Winger",
]
POS_RANK = {p: i for i, p in enumerate(POS_ORDER)}


def load_pks() -> pd.DataFrame:
    vfb = pd.read_csv(ROOT / "vfb_pk_datensatz.csv", sep=";", encoding="utf-8-sig")
    vfb = pd.DataFrame({
        "verein": "VfB Stuttgart",
        "pk_datum": vfb["Datum der PK"],
        "spieldatum": vfb["Datum des folgenden Spiels"],
        "spiel": vfb["Das Spiel selber"],
        "text": vfb["Bereinigter Text"],
    })

    others = []
    for f in ["dataset_bayer_munich.csv", "dataset_dortmund.csv"]:
        d = pd.read_csv(ROOT / f, encoding="utf-8-sig")
        d = d.rename(columns={"pk_upload_datum": "pk_datum", "wettbewerb": "wettbewerb_pk"})
        others.append(d[["verein", "trainer", "pk_datum", "spieldatum", "spiel",
                         "wettbewerb_pk", "video_id", "quelle", "text"]])

    pks = pd.concat([vfb, *others], ignore_index=True)
    pks["club_id"] = pks["verein"].map(CLUB_IDS)
    pks["spieldatum"] = pd.to_datetime(pks["spieldatum"])
    pks["pk_datum"] = pd.to_datetime(pks["pk_datum"])
    return pks


def load_games() -> pd.DataFrame:
    g = pd.read_csv(DATA / "games.csv", parse_dates=["date"])
    rows = []
    for side, other in [("home", "away"), ("away", "home")]:
        x = g[g[f"{side}_club_id"].isin(CLUB_IDS.values())]
        rows.append(pd.DataFrame({
            "game_id": x["game_id"],
            "club_id": x[f"{side}_club_id"],
            "spieldatum": x["date"],
            "competition_id": x["competition_id"],
            "heim_auswaerts": "heim" if side == "home" else "auswaerts",
            "gegner": x[f"{other}_club_name"],
            "trainer_tm": x[f"{side}_club_manager_name"],
            "formation": x[f"{side}_club_formation"],
            "tore": x[f"{side}_club_goals"],
            "gegentore": x[f"{other}_club_goals"],
        }))
    return pd.concat(rows, ignore_index=True)


def load_startelf() -> pd.DataFrame:
    l = pd.read_csv(DATA / "game_lineups.csv", dtype={"number": str})
    l = l[l["club_id"].isin(CLUB_IDS.values()) & (l["type"] == "starting_lineup")].copy()
    l["rank"] = l["position"].map(POS_RANK)
    missing = l.loc[l["rank"].isna(), "position"].unique()
    assert len(missing) == 0, f"Unbekannte Positionen: {missing}"
    l = l.sort_values(["game_id", "club_id", "rank", "number"])

    def agg(x: pd.DataFrame) -> pd.Series:
        cap = x.loc[x["team_captain"] == 1, "player_name"]
        return pd.Series({
            "startelf": "; ".join(x["player_name"]),
            "startelf_ids": "; ".join(x["player_id"].astype(str)),
            "startelf_positionen": "; ".join(x["position"]),
            "startelf_nummern": "; ".join(x["number"].fillna("")),
            "kapitaen": cap.iloc[0] if len(cap) else None,
            "anzahl_startelf": len(x),
        })

    return l.groupby(["game_id", "club_id"]).apply(agg, include_groups=False).reset_index()


def main() -> None:
    pks = load_pks()
    games = load_games()
    xi = load_startelf()

    df = pks.merge(games, on=["club_id", "spieldatum"], how="left", validate="one_to_one")
    df = df.merge(xi, on=["game_id", "club_id"], how="left", validate="many_to_one")

    # Wettbewerb laut Transfermarkt; ohne gefundenes Spiel der Wert aus dem PK-Datensatz
    df["wettbewerb"] = df["competition_id"].map(WETTBEWERB).fillna(df["wettbewerb_pk"])
    # VfB-PKs haben keine Trainer-Spalte -> Trainer laut Transfermarkt
    df["trainer"] = df["trainer"].fillna(df["trainer_tm"])
    df["tage_pk_bis_spiel"] = (df["spieldatum"] - df["pk_datum"]).dt.days

    cols = [
        "verein", "trainer", "pk_datum", "spieldatum", "tage_pk_bis_spiel", "spiel",
        "wettbewerb", "heim_auswaerts", "gegner", "tore", "gegentore", "formation",
        "game_id", "club_id", "kapitaen", "anzahl_startelf",
        "startelf", "startelf_ids", "startelf_positionen", "startelf_nummern",
        "video_id", "quelle", "text",
    ]
    df = df[cols].sort_values(["verein", "spieldatum"]).reset_index(drop=True)
    df["pk_datum"] = df["pk_datum"].dt.date
    df["spieldatum"] = df["spieldatum"].dt.date
    df.to_csv(OUT, index=False, encoding="utf-8-sig")

    print(f"{len(df)} PKs -> {OUT.name}")
    print(df.groupby(["verein", "trainer"]).agg(
        pks=("text", "size"),
        mit_spiel=("game_id", "count"),
        mit_startelf=("startelf", "count"),
        von=("spieldatum", "min"),
        bis=("spieldatum", "max"),
    ))
    ohne = df[df["startelf"].isna()]
    if len(ohne):
        print("\nOhne Startelf:")
        print(ohne[["verein", "spieldatum", "spiel", "game_id"]].to_string())


if __name__ == "__main__":
    main()
