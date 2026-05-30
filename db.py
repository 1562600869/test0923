import sqlite3
import os

DB_PATH = 'basketball.db'

VALID_GAME_TYPES = {'常规赛', '季后赛', '友谊赛'}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            player1 TEXT,
            player2 TEXT,
            player3 TEXT,
            home_region TEXT
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            home_team_id INTEGER NOT NULL,
            away_team_id INTEGER NOT NULL,
            game_date TEXT NOT NULL,
            home_score INTEGER NOT NULL CHECK(home_score >= 0),
            away_score INTEGER NOT NULL CHECK(away_score >= 0),
            game_type TEXT NOT NULL CHECK(game_type IN ('常规赛', '季后赛', '友谊赛')),
            FOREIGN KEY (home_team_id) REFERENCES teams(id),
            FOREIGN KEY (away_team_id) REFERENCES teams(id),
            UNIQUE(home_team_id, away_team_id, game_date)
        )
    ''')
    
    c.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='uq_game_match'")
    if not c.fetchone():
        c.execute('''
            CREATE TEMPORARY TABLE games_backup AS SELECT * FROM games
        ''')
        c.execute('DROP TABLE IF EXISTS games')
        c.execute('''
            CREATE TABLE games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                home_team_id INTEGER NOT NULL,
                away_team_id INTEGER NOT NULL,
                game_date TEXT NOT NULL,
                home_score INTEGER NOT NULL CHECK(home_score >= 0),
                away_score INTEGER NOT NULL CHECK(away_score >= 0),
                game_type TEXT NOT NULL CHECK(game_type IN ('常规赛', '季后赛', '友谊赛')),
                FOREIGN KEY (home_team_id) REFERENCES teams(id),
                FOREIGN KEY (away_team_id) REFERENCES teams(id),
                UNIQUE(home_team_id, away_team_id, game_date)
            )
        ''')
        c.execute('''
            INSERT OR IGNORE INTO games
            SELECT id, home_team_id, away_team_id, game_date, home_score, away_score, game_type
            FROM games_backup
        ''')
        c.execute('DROP TABLE games_backup')
    
    conn.commit()
    conn.close()

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def add_team(name, players, home_region):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT INTO teams (name, player1, player2, player3, home_region)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, players[0] if len(players) > 0 else None,
              players[1] if len(players) > 1 else None,
              players[2] if len(players) > 2 else None,
              home_region))
        conn.commit()
        return c.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_all_teams():
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM teams')
    teams = [dict(row) for row in c.fetchall()]
    conn.close()
    return teams

def delete_team(team_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('DELETE FROM games WHERE home_team_id = ? OR away_team_id = ?', (team_id, team_id))
    c.execute('DELETE FROM teams WHERE id = ?', (team_id,))
    conn.commit()
    conn.close()

def add_game(home_team_id, away_team_id, game_date, home_score, away_score, game_type):
    if game_type not in VALID_GAME_TYPES:
        return None, '比赛类型只能是：常规赛、季后赛、友谊赛'
    
    try:
        home_score_val = int(home_score)
        away_score_val = int(away_score)
    except (TypeError, ValueError):
        return None, '得分必须为整数'
    
    if home_score_val < 0 or away_score_val < 0:
        return None, '得分不能为负数'
    
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT INTO games (home_team_id, away_team_id, game_date, home_score, away_score, game_type)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (home_team_id, away_team_id, game_date, home_score_val, away_score_val, game_type))
        conn.commit()
        return c.lastrowid, None
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if 'UNIQUE constraint' in msg:
            return None, '该场比赛记录已存在（同主客队同日期）'
        return None, '数据校验失败：' + msg
    finally:
        conn.close()

def get_all_games():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT g.*, 
               ht.name as home_team_name, 
               at.name as away_team_name
        FROM games g
        JOIN teams ht ON g.home_team_id = ht.id
        JOIN teams at ON g.away_team_id = at.id
        ORDER BY g.game_date DESC
    ''')
    games = [dict(row) for row in c.fetchall()]
    conn.close()
    return games

def delete_game(game_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('DELETE FROM games WHERE id = ?', (game_id,))
    conn.commit()
    conn.close()

def calculate_standings():
    teams = get_all_teams()
    standings = []
    
    for team in teams:
        team_id = team['id']
        points = 0
        wins = 0
        losses = 0
        draws = 0
        games_played = 0
        
        conn = get_connection()
        c = conn.cursor()
        
        c.execute('''
            SELECT home_team_id, home_score, away_score, game_type
            FROM games
            WHERE home_team_id = ? OR away_team_id = ?
        ''', (team_id, team_id))
        
        games = c.fetchall()
        conn.close()
        
        for game in games:
            game_home_team_id, home_score, away_score, game_type = game
            
            if game_type == '友谊赛':
                continue
                
            games_played += 1
            
            if game_home_team_id == team_id:
                team_score = home_score
                opponent_score = away_score
            else:
                team_score = away_score
                opponent_score = home_score
            
            if team_score > opponent_score:
                wins += 1
                if game_type == '常规赛':
                    points += 3
                elif game_type == '季后赛':
                    points += 5
            elif team_score < opponent_score:
                losses += 1
            else:
                draws += 1
                if game_type == '常规赛':
                    points += 1
        
        standings.append({
            'id': team_id,
            'name': team['name'],
            'points': points,
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'games_played': games_played
        })
    
    standings.sort(key=lambda x: (-x['points'], -x['wins']))
    return standings

def get_team_history(team_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT g.*, 
               ht.name as home_team_name, 
               at.name as away_team_name
        FROM games g
        JOIN teams ht ON g.home_team_id = ht.id
        JOIN teams at ON g.away_team_id = at.id
        WHERE g.home_team_id = ? OR g.away_team_id = ?
        ORDER BY g.game_date DESC
    ''', (team_id, team_id))
    
    games = []
    for row in c.fetchall():
        game = dict(row)
        is_home = game['home_team_id'] == team_id
        
        if is_home:
            team_score = game['home_score']
            opponent_score = game['away_score']
            opponent = game['away_team_name']
        else:
            team_score = game['away_score']
            opponent_score = game['home_score']
            opponent = game['home_team_name']
        
        if team_score > opponent_score:
            result = '胜'
        elif team_score < opponent_score:
            result = '负'
        else:
            result = '平'
        
        games.append({
            'id': game['id'],
            'opponent': opponent,
            'team_score': team_score,
            'opponent_score': opponent_score,
            'result': result,
            'game_date': game['game_date'],
            'game_type': game['game_type'],
            'is_home': is_home
        })
    
    conn.close()
    return games
