-- =====================================================================
--  PL_A | Premier League 2021/22 - 2025/26
--  0 Setup | 1 Staging | 2 Raw data checks | 3 Dimensions | 4 Facts
--  5 View  | 6 Foreign keys | 7 Model checks | 8 Drop staging | 9 Analysis
--
--  Before running: the CSV folder path is written inside every LOAD DATA.
--  If your folder is different: Find & Replace once on
--  C:/Users/Nabel/Downloads/scripts/data/
-- =====================================================================

-- ---------------------------------------------------------------------
--  0) Setup
-- ---------------------------------------------------------------------
SET NAMES utf8mb4;
SET GLOBAL local_infile = 1;

CREATE DATABASE IF NOT EXISTS PL_A CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE PL_A;

-- Temp table that collects all check results (shown once at the end of section 8)
DROP TEMPORARY TABLE IF EXISTS tmp_checks;
CREATE TEMPORARY TABLE tmp_checks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    check_name VARCHAR(150),
    actual DECIMAL(20,2),
    expected DECIMAL(20,2)
);

-- NOT NULL + LEFT JOIN only protect us if strict mode is ON
INSERT INTO tmp_checks (check_name, actual, expected)
SELECT '[0] strict mode ON', @@sql_mode LIKE '%STRICT_TRANS_TABLES%', 1
UNION ALL
SELECT '[0] local_infile ON', @@GLOBAL.local_infile, 1;

-- ---------------------------------------------------------------------
--  1) Staging: raw copy of the 16 CSV files (stg_* tables)
--     Cleaning: TRIM, empty -> NULL, dd/mm/yyyy -> DATE, repeated header rows removed.
--     Opponent files: Team = squad name without the 'vs ' prefix.
-- ---------------------------------------------------------------------

DROP TABLE IF EXISTS stg_matches;
CREATE TABLE stg_matches (
    match_id INT AUTO_INCREMENT PRIMARY KEY,
    Season VARCHAR(15), League VARCHAR(10), `Date` DATE, `Time` TIME,
    HomeTeam VARCHAR(60), AwayTeam VARCHAR(60),
    FTHG TINYINT, FTAG TINYINT, FTR CHAR(1), HTHG TINYINT, HTAG TINYINT, HTR CHAR(1),
    Referee VARCHAR(80),
    HS SMALLINT, `AS` SMALLINT, HST SMALLINT, AST SMALLINT, HF SMALLINT, AF SMALLINT,
    HC SMALLINT, AC SMALLINT, HY TINYINT, AY TINYINT, HR TINYINT, AR TINYINT,
    KEY idx_season (Season)
) CHARACTER SET utf8mb4;

-- Matches.csv: edited version (25 columns). If you have the original (165 columns), add @Div after @League.
LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/Matches.csv'
INTO TABLE stg_matches CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@Season, @League, @Date, @Time, @HomeTeam, @AwayTeam, @FTHG, @FTAG, @FTR, @HTHG, @HTAG, @HTR, @Referee,
 @HS, @AS, @HST, @AST, @HF, @AF, @HC, @AC, @HY, @AY, @HR, @AR)
SET
    Season = NULLIF(TRIM(@Season), ''), League = NULLIF(TRIM(@League), ''),
    `Date` = COALESCE(STR_TO_DATE(TRIM(@Date), '%d/%m/%Y'), STR_TO_DATE(TRIM(@Date), '%Y-%m-%d')),
    `Time` = STR_TO_DATE(NULLIF(TRIM(@Time), ''), '%H:%i'),
    HomeTeam = NULLIF(TRIM(@HomeTeam), ''), AwayTeam = NULLIF(TRIM(@AwayTeam), ''),
    FTHG = NULLIF(TRIM(@FTHG), ''), FTAG = NULLIF(TRIM(@FTAG), ''), FTR = NULLIF(TRIM(@FTR), ''),
    HTHG = NULLIF(TRIM(@HTHG), ''), HTAG = NULLIF(TRIM(@HTAG), ''), HTR = NULLIF(TRIM(@HTR), ''),
    Referee = NULLIF(TRIM(@Referee), ''),
    HS = NULLIF(TRIM(@HS), ''), `AS` = NULLIF(TRIM(@AS), ''), HST = NULLIF(TRIM(@HST), ''), AST = NULLIF(TRIM(@AST), ''),
    HF = NULLIF(TRIM(@HF), ''), AF = NULLIF(TRIM(@AF), ''), HC = NULLIF(TRIM(@HC), ''), AC = NULLIF(TRIM(@AC), ''),
    HY = NULLIF(TRIM(@HY), ''), AY = NULLIF(TRIM(@AY), ''), HR = NULLIF(TRIM(@HR), ''), AR = NULLIF(TRIM(@AR), '');

DROP TABLE IF EXISTS stg_rank_overall;
CREATE TABLE stg_rank_overall (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Rk` SMALLINT, `Squad` VARCHAR(50), `MP` SMALLINT, `W` SMALLINT,
    `D` SMALLINT, `L` SMALLINT, `GF` SMALLINT, `GA` SMALLINT,
    `GD` SMALLINT, `Pts` SMALLINT, `Pts_per_MP` DECIMAL(8,2), `Attendance` INT,
    `Top_Team_Scorer` VARCHAR(100), `Goalkeeper` VARCHAR(100), `Notes` VARCHAR(100), `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_rank_overall_2021_2026.csv'
INTO TABLE stg_rank_overall CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16)
SET
    `Rk` = NULLIF(TRIM(@c1), ''), `Squad` = NULLIF(TRIM(@c2), ''), `MP` = NULLIF(TRIM(@c3), ''),
    `W` = NULLIF(TRIM(@c4), ''), `D` = NULLIF(TRIM(@c5), ''), `L` = NULLIF(TRIM(@c6), ''),
    `GF` = NULLIF(TRIM(@c7), ''), `GA` = NULLIF(TRIM(@c8), ''), `GD` = NULLIF(TRIM(@c9), ''),
    `Pts` = NULLIF(TRIM(@c10), ''), `Pts_per_MP` = NULLIF(TRIM(@c11), ''), `Attendance` = NULLIF(TRIM(@c12), ''),
    `Top_Team_Scorer` = NULLIF(TRIM(@c13), ''), `Goalkeeper` = NULLIF(TRIM(@c14), ''), `Notes` = NULLIF(TRIM(@c15), ''),
    `Season` = NULLIF(TRIM(@c16), '');

DROP TABLE IF EXISTS stg_rank_home_away;
CREATE TABLE stg_rank_home_away (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Rk` SMALLINT, `Squad` VARCHAR(50), `Home_MP` SMALLINT, `Home_W` SMALLINT,
    `Home_D` SMALLINT, `Home_L` SMALLINT, `Home_GF` SMALLINT, `Home_GA` SMALLINT,
    `Home_GD` SMALLINT, `Home_Pts` SMALLINT, `Home_Pts_per_MP` DECIMAL(8,2), `Away_MP` SMALLINT,
    `Away_W` SMALLINT, `Away_D` SMALLINT, `Away_L` SMALLINT, `Away_GF` SMALLINT,
    `Away_GA` SMALLINT, `Away_GD` SMALLINT, `Away_Pts` SMALLINT, `Away_Pts_per_MP` DECIMAL(8,2),
    `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_rank_home_away_2021_2026.csv'
INTO TABLE stg_rank_home_away CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21)
SET
    `Rk` = NULLIF(TRIM(@c1), ''), `Squad` = NULLIF(TRIM(@c2), ''), `Home_MP` = NULLIF(TRIM(@c3), ''),
    `Home_W` = NULLIF(TRIM(@c4), ''), `Home_D` = NULLIF(TRIM(@c5), ''), `Home_L` = NULLIF(TRIM(@c6), ''),
    `Home_GF` = NULLIF(TRIM(@c7), ''), `Home_GA` = NULLIF(TRIM(@c8), ''), `Home_GD` = NULLIF(TRIM(@c9), ''),
    `Home_Pts` = NULLIF(TRIM(@c10), ''), `Home_Pts_per_MP` = NULLIF(TRIM(@c11), ''), `Away_MP` = NULLIF(TRIM(@c12), ''),
    `Away_W` = NULLIF(TRIM(@c13), ''), `Away_D` = NULLIF(TRIM(@c14), ''), `Away_L` = NULLIF(TRIM(@c15), ''),
    `Away_GF` = NULLIF(TRIM(@c16), ''), `Away_GA` = NULLIF(TRIM(@c17), ''), `Away_GD` = NULLIF(TRIM(@c18), ''),
    `Away_Pts` = NULLIF(TRIM(@c19), ''), `Away_Pts_per_MP` = NULLIF(TRIM(@c20), ''), `Season` = NULLIF(TRIM(@c21), '');

DROP TABLE IF EXISTS stg_squad_stats;
CREATE TABLE stg_squad_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Age` DECIMAL(8,2), `Poss` DECIMAL(8,2),
    `Playing_Time_MP` SMALLINT, `Playing_Time_Starts` SMALLINT, `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2),
    `Performance_Gls` SMALLINT, `Performance_Ast` SMALLINT, `Performance_G_plus_A` SMALLINT, `Performance_G_minus_PK` SMALLINT,
    `Performance_PK` SMALLINT, `Performance_PKatt` SMALLINT, `Performance_CrdY` SMALLINT, `Performance_CrdR` SMALLINT,
    `Per90_Gls` DECIMAL(8,2), `Per90_Ast` DECIMAL(8,2), `Per90_G_plus_A` DECIMAL(8,2), `Per90_G_minus_PK` DECIMAL(8,2),
    `Per90_G_plus_A_minus_PK` DECIMAL(8,2), `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_squad_stats_2021_2026.csv'
INTO TABLE stg_squad_stats CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Age` = NULLIF(TRIM(@c3), ''),
    `Poss` = NULLIF(TRIM(@c4), ''), `Playing_Time_MP` = NULLIF(TRIM(@c5), ''), `Playing_Time_Starts` = NULLIF(TRIM(@c6), ''),
    `Playing_Time_Min` = NULLIF(TRIM(@c7), ''), `Playing_Time_90s` = NULLIF(TRIM(@c8), ''), `Performance_Gls` = NULLIF(TRIM(@c9), ''),
    `Performance_Ast` = NULLIF(TRIM(@c10), ''), `Performance_G_plus_A` = NULLIF(TRIM(@c11), ''), `Performance_G_minus_PK` = NULLIF(TRIM(@c12), ''),
    `Performance_PK` = NULLIF(TRIM(@c13), ''), `Performance_PKatt` = NULLIF(TRIM(@c14), ''), `Performance_CrdY` = NULLIF(TRIM(@c15), ''),
    `Performance_CrdR` = NULLIF(TRIM(@c16), ''), `Per90_Gls` = NULLIF(TRIM(@c17), ''), `Per90_Ast` = NULLIF(TRIM(@c18), ''),
    `Per90_G_plus_A` = NULLIF(TRIM(@c19), ''), `Per90_G_minus_PK` = NULLIF(TRIM(@c20), ''), `Per90_G_plus_A_minus_PK` = NULLIF(TRIM(@c21), ''),
    `Season` = NULLIF(TRIM(@c22), '');

DROP TABLE IF EXISTS stg_squad_shooting;
CREATE TABLE stg_squad_shooting (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Nineties` DECIMAL(8,2), `Standard_Gls` SMALLINT,
    `Standard_Sh` SMALLINT, `Standard_SoT` SMALLINT, `Standard_SoT_Pct` DECIMAL(8,2), `Standard_Sh_per_90` DECIMAL(8,2),
    `Standard_SoT_per_90` DECIMAL(8,2), `Standard_G_per_Sh` DECIMAL(8,2), `Standard_G_per_SoT` DECIMAL(8,2), `Standard_PK` SMALLINT,
    `Standard_PKatt` SMALLINT, `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_squad_shooting_2021_2026.csv'
INTO TABLE stg_squad_shooting CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Nineties` = NULLIF(TRIM(@c3), ''),
    `Standard_Gls` = NULLIF(TRIM(@c4), ''), `Standard_Sh` = NULLIF(TRIM(@c5), ''), `Standard_SoT` = NULLIF(TRIM(@c6), ''),
    `Standard_SoT_Pct` = NULLIF(TRIM(@c7), ''), `Standard_Sh_per_90` = NULLIF(TRIM(@c8), ''), `Standard_SoT_per_90` = NULLIF(TRIM(@c9), ''),
    `Standard_G_per_Sh` = NULLIF(TRIM(@c10), ''), `Standard_G_per_SoT` = NULLIF(TRIM(@c11), ''), `Standard_PK` = NULLIF(TRIM(@c12), ''),
    `Standard_PKatt` = NULLIF(TRIM(@c13), ''), `Season` = NULLIF(TRIM(@c14), '');

DROP TABLE IF EXISTS stg_squad_goalkeeping;
CREATE TABLE stg_squad_goalkeeping (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Playing_Time_MP` SMALLINT, `Playing_Time_Starts` SMALLINT,
    `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2), `Performance_GA` SMALLINT, `Performance_GA90` DECIMAL(8,2),
    `Performance_SoTA` SMALLINT, `Performance_Saves` SMALLINT, `Performance_Save_Pct` DECIMAL(8,2), `Performance_W` SMALLINT,
    `Performance_D` SMALLINT, `Performance_L` SMALLINT, `Performance_CS` SMALLINT, `Performance_CS_Pct` DECIMAL(8,2),
    `Penalty_Kicks_PKatt` SMALLINT, `Penalty_Kicks_PKA` SMALLINT, `Penalty_Kicks_PKsv` SMALLINT, `Penalty_Kicks_PKm` SMALLINT,
    `Penalty_Kicks_Save_Pct` DECIMAL(8,2), `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_squad_goalkeeping_2021_2026.csv'
INTO TABLE stg_squad_goalkeeping CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Playing_Time_MP` = NULLIF(TRIM(@c3), ''),
    `Playing_Time_Starts` = NULLIF(TRIM(@c4), ''), `Playing_Time_Min` = NULLIF(TRIM(@c5), ''), `Playing_Time_90s` = NULLIF(TRIM(@c6), ''),
    `Performance_GA` = NULLIF(TRIM(@c7), ''), `Performance_GA90` = NULLIF(TRIM(@c8), ''), `Performance_SoTA` = NULLIF(TRIM(@c9), ''),
    `Performance_Saves` = NULLIF(TRIM(@c10), ''), `Performance_Save_Pct` = NULLIF(TRIM(@c11), ''), `Performance_W` = NULLIF(TRIM(@c12), ''),
    `Performance_D` = NULLIF(TRIM(@c13), ''), `Performance_L` = NULLIF(TRIM(@c14), ''), `Performance_CS` = NULLIF(TRIM(@c15), ''),
    `Performance_CS_Pct` = NULLIF(TRIM(@c16), ''), `Penalty_Kicks_PKatt` = NULLIF(TRIM(@c17), ''), `Penalty_Kicks_PKA` = NULLIF(TRIM(@c18), ''),
    `Penalty_Kicks_PKsv` = NULLIF(TRIM(@c19), ''), `Penalty_Kicks_PKm` = NULLIF(TRIM(@c20), ''), `Penalty_Kicks_Save_Pct` = NULLIF(TRIM(@c21), ''),
    `Season` = NULLIF(TRIM(@c22), '');

DROP TABLE IF EXISTS stg_squad_misc;
CREATE TABLE stg_squad_misc (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Nineties` DECIMAL(8,2), `Performance_CrdY` SMALLINT,
    `Performance_CrdR` SMALLINT, `Performance_2CrdY` SMALLINT, `Performance_Fls` SMALLINT, `Performance_Fld` SMALLINT,
    `Performance_Off` SMALLINT, `Performance_Crs` SMALLINT, `Performance_Int` SMALLINT, `Performance_TklW` SMALLINT,
    `Performance_PKwon` DECIMAL(8,2), `Performance_PKcon` DECIMAL(8,2), `Performance_OG` SMALLINT, `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_squad_misc_2021_2026.csv'
INTO TABLE stg_squad_misc CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Nineties` = NULLIF(TRIM(@c3), ''),
    `Performance_CrdY` = NULLIF(TRIM(@c4), ''), `Performance_CrdR` = NULLIF(TRIM(@c5), ''), `Performance_2CrdY` = NULLIF(TRIM(@c6), ''),
    `Performance_Fls` = NULLIF(TRIM(@c7), ''), `Performance_Fld` = NULLIF(TRIM(@c8), ''), `Performance_Off` = NULLIF(TRIM(@c9), ''),
    `Performance_Crs` = NULLIF(TRIM(@c10), ''), `Performance_Int` = NULLIF(TRIM(@c11), ''), `Performance_TklW` = NULLIF(TRIM(@c12), ''),
    `Performance_PKwon` = NULLIF(TRIM(@c13), ''), `Performance_PKcon` = NULLIF(TRIM(@c14), ''), `Performance_OG` = NULLIF(TRIM(@c15), ''),
    `Season` = NULLIF(TRIM(@c16), '');

DROP TABLE IF EXISTS stg_squad_playingtime;
CREATE TABLE stg_squad_playingtime (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Age` DECIMAL(8,2), `Playing_Time_MP` SMALLINT,
    `Playing_Time_Min` SMALLINT, `Playing_Time_Mn_per_MP` SMALLINT, `Playing_Time_Min_Pct` SMALLINT, `Playing_Time_90s` DECIMAL(8,2),
    `Starts` SMALLINT, `Starts_Mn_per_Start` SMALLINT, `Starts_Compl` SMALLINT, `Subs` SMALLINT,
    `Subs_Mn_per_Sub` SMALLINT, `Subs_unSub` SMALLINT, `Team_Success_PPM` DECIMAL(8,2), `Team_Success_onG` SMALLINT,
    `Team_Success_onGA` SMALLINT, `Team_Success_Plus_Minus` SMALLINT, `Team_Success_Plus_Minus90` DECIMAL(8,2), `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_squad_playingtime_2021_2026.csv'
INTO TABLE stg_squad_playingtime CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Age` = NULLIF(TRIM(@c3), ''),
    `Playing_Time_MP` = NULLIF(TRIM(@c4), ''), `Playing_Time_Min` = NULLIF(TRIM(@c5), ''), `Playing_Time_Mn_per_MP` = NULLIF(TRIM(@c6), ''),
    `Playing_Time_Min_Pct` = NULLIF(TRIM(@c7), ''), `Playing_Time_90s` = NULLIF(TRIM(@c8), ''), `Starts` = NULLIF(TRIM(@c9), ''),
    `Starts_Mn_per_Start` = NULLIF(TRIM(@c10), ''), `Starts_Compl` = NULLIF(TRIM(@c11), ''), `Subs` = NULLIF(TRIM(@c12), ''),
    `Subs_Mn_per_Sub` = NULLIF(TRIM(@c13), ''), `Subs_unSub` = NULLIF(TRIM(@c14), ''), `Team_Success_PPM` = NULLIF(TRIM(@c15), ''),
    `Team_Success_onG` = NULLIF(TRIM(@c16), ''), `Team_Success_onGA` = NULLIF(TRIM(@c17), ''), `Team_Success_Plus_Minus` = NULLIF(TRIM(@c18), ''),
    `Team_Success_Plus_Minus90` = NULLIF(TRIM(@c19), ''), `Season` = NULLIF(TRIM(@c20), '');

DROP TABLE IF EXISTS stg_opponent_stats;
CREATE TABLE stg_opponent_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Age` DECIMAL(8,2), `Poss` DECIMAL(8,2),
    `Playing_Time_MP` SMALLINT, `Playing_Time_Starts` SMALLINT, `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2),
    `Performance_Gls` SMALLINT, `Performance_Ast` SMALLINT, `Performance_G_plus_A` SMALLINT, `Performance_G_minus_PK` SMALLINT,
    `Performance_PK` SMALLINT, `Performance_PKatt` SMALLINT, `Performance_CrdY` SMALLINT, `Performance_CrdR` SMALLINT,
    `Per90_Gls` DECIMAL(8,2), `Per90_Ast` DECIMAL(8,2), `Per90_G_plus_A` DECIMAL(8,2), `Per90_G_minus_PK` DECIMAL(8,2),
    `Per90_G_plus_A_minus_PK` DECIMAL(8,2), `Season` VARCHAR(9),
    Team VARCHAR(50) GENERATED ALWAYS AS (SUBSTRING(`Squad`, 4)) STORED,
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_opponent_stats_2021_2026.csv'
INTO TABLE stg_opponent_stats CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Age` = NULLIF(TRIM(@c3), ''),
    `Poss` = NULLIF(TRIM(@c4), ''), `Playing_Time_MP` = NULLIF(TRIM(@c5), ''), `Playing_Time_Starts` = NULLIF(TRIM(@c6), ''),
    `Playing_Time_Min` = NULLIF(TRIM(@c7), ''), `Playing_Time_90s` = NULLIF(TRIM(@c8), ''), `Performance_Gls` = NULLIF(TRIM(@c9), ''),
    `Performance_Ast` = NULLIF(TRIM(@c10), ''), `Performance_G_plus_A` = NULLIF(TRIM(@c11), ''), `Performance_G_minus_PK` = NULLIF(TRIM(@c12), ''),
    `Performance_PK` = NULLIF(TRIM(@c13), ''), `Performance_PKatt` = NULLIF(TRIM(@c14), ''), `Performance_CrdY` = NULLIF(TRIM(@c15), ''),
    `Performance_CrdR` = NULLIF(TRIM(@c16), ''), `Per90_Gls` = NULLIF(TRIM(@c17), ''), `Per90_Ast` = NULLIF(TRIM(@c18), ''),
    `Per90_G_plus_A` = NULLIF(TRIM(@c19), ''), `Per90_G_minus_PK` = NULLIF(TRIM(@c20), ''), `Per90_G_plus_A_minus_PK` = NULLIF(TRIM(@c21), ''),
    `Season` = NULLIF(TRIM(@c22), '');

DROP TABLE IF EXISTS stg_opponent_shooting;
CREATE TABLE stg_opponent_shooting (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Nineties` DECIMAL(8,2), `Standard_Gls` SMALLINT,
    `Standard_Sh` SMALLINT, `Standard_SoT` SMALLINT, `Standard_SoT_Pct` DECIMAL(8,2), `Standard_Sh_per_90` DECIMAL(8,2),
    `Standard_SoT_per_90` DECIMAL(8,2), `Standard_G_per_Sh` DECIMAL(8,2), `Standard_G_per_SoT` DECIMAL(8,2), `Standard_PK` SMALLINT,
    `Standard_PKatt` SMALLINT, `Season` VARCHAR(9),
    Team VARCHAR(50) GENERATED ALWAYS AS (SUBSTRING(`Squad`, 4)) STORED,
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_oppenent_shooting_2021_2026.csv'
INTO TABLE stg_opponent_shooting CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Nineties` = NULLIF(TRIM(@c3), ''),
    `Standard_Gls` = NULLIF(TRIM(@c4), ''), `Standard_Sh` = NULLIF(TRIM(@c5), ''), `Standard_SoT` = NULLIF(TRIM(@c6), ''),
    `Standard_SoT_Pct` = NULLIF(TRIM(@c7), ''), `Standard_Sh_per_90` = NULLIF(TRIM(@c8), ''), `Standard_SoT_per_90` = NULLIF(TRIM(@c9), ''),
    `Standard_G_per_Sh` = NULLIF(TRIM(@c10), ''), `Standard_G_per_SoT` = NULLIF(TRIM(@c11), ''), `Standard_PK` = NULLIF(TRIM(@c12), ''),
    `Standard_PKatt` = NULLIF(TRIM(@c13), ''), `Season` = NULLIF(TRIM(@c14), '');

DROP TABLE IF EXISTS stg_opponent_goalkeeping;
CREATE TABLE stg_opponent_goalkeeping (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Playing_Time_MP` SMALLINT, `Playing_Time_Starts` SMALLINT,
    `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2), `Performance_GA` SMALLINT, `Performance_GA90` DECIMAL(8,2),
    `Performance_SoTA` SMALLINT, `Performance_Saves` SMALLINT, `Performance_Save_Pct` DECIMAL(8,2), `Performance_W` SMALLINT,
    `Performance_D` SMALLINT, `Performance_L` SMALLINT, `Performance_CS` SMALLINT, `Performance_CS_Pct` DECIMAL(8,2),
    `Penalty_Kicks_PKatt` SMALLINT, `Penalty_Kicks_PKA` SMALLINT, `Penalty_Kicks_PKsv` SMALLINT, `Penalty_Kicks_PKm` SMALLINT,
    `Penalty_Kicks_Save_Pct` DECIMAL(8,2), `Season` VARCHAR(9),
    Team VARCHAR(50) GENERATED ALWAYS AS (SUBSTRING(`Squad`, 4)) STORED,
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_oppenent_goalkeeping_2021_2026.csv'
INTO TABLE stg_opponent_goalkeeping CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Playing_Time_MP` = NULLIF(TRIM(@c3), ''),
    `Playing_Time_Starts` = NULLIF(TRIM(@c4), ''), `Playing_Time_Min` = NULLIF(TRIM(@c5), ''), `Playing_Time_90s` = NULLIF(TRIM(@c6), ''),
    `Performance_GA` = NULLIF(TRIM(@c7), ''), `Performance_GA90` = NULLIF(TRIM(@c8), ''), `Performance_SoTA` = NULLIF(TRIM(@c9), ''),
    `Performance_Saves` = NULLIF(TRIM(@c10), ''), `Performance_Save_Pct` = NULLIF(TRIM(@c11), ''), `Performance_W` = NULLIF(TRIM(@c12), ''),
    `Performance_D` = NULLIF(TRIM(@c13), ''), `Performance_L` = NULLIF(TRIM(@c14), ''), `Performance_CS` = NULLIF(TRIM(@c15), ''),
    `Performance_CS_Pct` = NULLIF(TRIM(@c16), ''), `Penalty_Kicks_PKatt` = NULLIF(TRIM(@c17), ''), `Penalty_Kicks_PKA` = NULLIF(TRIM(@c18), ''),
    `Penalty_Kicks_PKsv` = NULLIF(TRIM(@c19), ''), `Penalty_Kicks_PKm` = NULLIF(TRIM(@c20), ''), `Penalty_Kicks_Save_Pct` = NULLIF(TRIM(@c21), ''),
    `Season` = NULLIF(TRIM(@c22), '');

DROP TABLE IF EXISTS stg_opponent_misc;
CREATE TABLE stg_opponent_misc (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Nineties` DECIMAL(8,2), `Performance_CrdY` SMALLINT,
    `Performance_CrdR` SMALLINT, `Performance_2CrdY` SMALLINT, `Performance_Fls` SMALLINT, `Performance_Fld` SMALLINT,
    `Performance_Off` SMALLINT, `Performance_Crs` SMALLINT, `Performance_Int` SMALLINT, `Performance_TklW` SMALLINT,
    `Performance_PKwon` DECIMAL(8,2), `Performance_PKcon` DECIMAL(8,2), `Performance_OG` SMALLINT, `Season` VARCHAR(9),
    Team VARCHAR(50) GENERATED ALWAYS AS (SUBSTRING(`Squad`, 4)) STORED,
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_oppenent_misc_2021_2026.csv'
INTO TABLE stg_opponent_misc CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Nineties` = NULLIF(TRIM(@c3), ''),
    `Performance_CrdY` = NULLIF(TRIM(@c4), ''), `Performance_CrdR` = NULLIF(TRIM(@c5), ''), `Performance_2CrdY` = NULLIF(TRIM(@c6), ''),
    `Performance_Fls` = NULLIF(TRIM(@c7), ''), `Performance_Fld` = NULLIF(TRIM(@c8), ''), `Performance_Off` = NULLIF(TRIM(@c9), ''),
    `Performance_Crs` = NULLIF(TRIM(@c10), ''), `Performance_Int` = NULLIF(TRIM(@c11), ''), `Performance_TklW` = NULLIF(TRIM(@c12), ''),
    `Performance_PKwon` = NULLIF(TRIM(@c13), ''), `Performance_PKcon` = NULLIF(TRIM(@c14), ''), `Performance_OG` = NULLIF(TRIM(@c15), ''),
    `Season` = NULLIF(TRIM(@c16), '');

DROP TABLE IF EXISTS stg_opponent_playingtime;
CREATE TABLE stg_opponent_playingtime (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Squad` VARCHAR(50), `Num_Players` SMALLINT, `Age` DECIMAL(8,2), `Playing_Time_MP` SMALLINT,
    `Playing_Time_Min` SMALLINT, `Playing_Time_Mn_per_MP` SMALLINT, `Playing_Time_Min_Pct` SMALLINT, `Playing_Time_90s` DECIMAL(8,2),
    `Starts` SMALLINT, `Starts_Mn_per_Start` SMALLINT, `Starts_Compl` SMALLINT, `Subs` SMALLINT,
    `Subs_Mn_per_Sub` SMALLINT, `Subs_unSub` SMALLINT, `Team_Success_PPM` DECIMAL(8,2), `Team_Success_onG` SMALLINT,
    `Team_Success_onGA` SMALLINT, `Team_Success_Plus_Minus` SMALLINT, `Team_Success_Plus_Minus90` DECIMAL(8,2), `Season` VARCHAR(9),
    Team VARCHAR(50) GENERATED ALWAYS AS (SUBSTRING(`Squad`, 4)) STORED,
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_oppenent_playingtime_2021_2026.csv'
INTO TABLE stg_opponent_playingtime CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20)
SET
    `Squad` = NULLIF(TRIM(@c1), ''), `Num_Players` = NULLIF(TRIM(@c2), ''), `Age` = NULLIF(TRIM(@c3), ''),
    `Playing_Time_MP` = NULLIF(TRIM(@c4), ''), `Playing_Time_Min` = NULLIF(TRIM(@c5), ''), `Playing_Time_Mn_per_MP` = NULLIF(TRIM(@c6), ''),
    `Playing_Time_Min_Pct` = NULLIF(TRIM(@c7), ''), `Playing_Time_90s` = NULLIF(TRIM(@c8), ''), `Starts` = NULLIF(TRIM(@c9), ''),
    `Starts_Mn_per_Start` = NULLIF(TRIM(@c10), ''), `Starts_Compl` = NULLIF(TRIM(@c11), ''), `Subs` = NULLIF(TRIM(@c12), ''),
    `Subs_Mn_per_Sub` = NULLIF(TRIM(@c13), ''), `Subs_unSub` = NULLIF(TRIM(@c14), ''), `Team_Success_PPM` = NULLIF(TRIM(@c15), ''),
    `Team_Success_onG` = NULLIF(TRIM(@c16), ''), `Team_Success_onGA` = NULLIF(TRIM(@c17), ''), `Team_Success_Plus_Minus` = NULLIF(TRIM(@c18), ''),
    `Team_Success_Plus_Minus90` = NULLIF(TRIM(@c19), ''), `Season` = NULLIF(TRIM(@c20), '');

DROP TABLE IF EXISTS stg_players_stats;
CREATE TABLE stg_players_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Rk` SMALLINT, `Player` VARCHAR(100), `Nation` VARCHAR(10), `Pos` VARCHAR(10),
    `Squad` VARCHAR(50), `Age` SMALLINT, `Born` SMALLINT, `Playing_Time_MP` SMALLINT,
    `Playing_Time_Starts` SMALLINT, `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2), `Performance_Gls` SMALLINT,
    `Performance_Ast` SMALLINT, `Performance_G_plus_A` SMALLINT, `Performance_G_minus_PK` SMALLINT, `Performance_PK` SMALLINT,
    `Performance_PKatt` SMALLINT, `Performance_CrdY` SMALLINT, `Performance_CrdR` SMALLINT, `Per90_Gls` DECIMAL(8,2),
    `Per90_Ast` DECIMAL(8,2), `Per90_G_plus_A` DECIMAL(8,2), `Per90_G_minus_PK` DECIMAL(8,2), `Per90_G_plus_A_minus_PK` DECIMAL(8,2),
    `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_players_stats_2021_2026.csv'
INTO TABLE stg_players_stats CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22, @c23, @c24,
 @dummy, @c26)
SET
    `Rk` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c1), '')), `Player` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c2), '')),
    `Nation` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c3), '')), `Pos` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c4), '')),
    `Squad` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c5), '')), `Age` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c6), '')),
    `Born` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c7), '')), `Playing_Time_MP` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c8), '')),
    `Playing_Time_Starts` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c9), '')), `Playing_Time_Min` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c10), '')),
    `Playing_Time_90s` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c11), '')), `Performance_Gls` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c12), '')),
    `Performance_Ast` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c13), '')), `Performance_G_plus_A` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c14), '')),
    `Performance_G_minus_PK` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c15), '')), `Performance_PK` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c16), '')),
    `Performance_PKatt` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c17), '')), `Performance_CrdY` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c18), '')),
    `Performance_CrdR` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c19), '')), `Per90_Gls` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c20), '')),
    `Per90_Ast` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c21), '')), `Per90_G_plus_A` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c22), '')),
    `Per90_G_minus_PK` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c23), '')), `Per90_G_plus_A_minus_PK` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c24), '')),
    `Season` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c26), ''));
DELETE FROM stg_players_stats WHERE id > 0 AND `Rk` IS NULL;

DROP TABLE IF EXISTS stg_players_shooting;
CREATE TABLE stg_players_shooting (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Rk` SMALLINT, `Player` VARCHAR(100), `Nation` VARCHAR(10), `Pos` VARCHAR(10),
    `Squad` VARCHAR(50), `Age` SMALLINT, `Born` SMALLINT, `Nineties` DECIMAL(8,2),
    `Standard_Gls` SMALLINT, `Standard_Sh` SMALLINT, `Standard_SoT` SMALLINT, `Standard_SoT_Pct` DECIMAL(8,2),
    `Standard_Sh_per_90` DECIMAL(8,2), `Standard_SoT_per_90` DECIMAL(8,2), `Standard_G_per_Sh` DECIMAL(8,2), `Standard_G_per_SoT` DECIMAL(8,2),
    `Standard_PK` SMALLINT, `Standard_PKatt` SMALLINT, `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_players_shooting_2021_2026.csv'
INTO TABLE stg_players_shooting CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @dummy, @c20)
SET
    `Rk` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c1), '')), `Player` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c2), '')),
    `Nation` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c3), '')), `Pos` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c4), '')),
    `Squad` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c5), '')), `Age` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c6), '')),
    `Born` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c7), '')), `Nineties` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c8), '')),
    `Standard_Gls` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c9), '')), `Standard_Sh` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c10), '')),
    `Standard_SoT` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c11), '')), `Standard_SoT_Pct` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c12), '')),
    `Standard_Sh_per_90` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c13), '')), `Standard_SoT_per_90` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c14), '')),
    `Standard_G_per_Sh` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c15), '')), `Standard_G_per_SoT` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c16), '')),
    `Standard_PK` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c17), '')), `Standard_PKatt` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c18), '')),
    `Season` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c20), ''));
DELETE FROM stg_players_shooting WHERE id > 0 AND `Rk` IS NULL;

DROP TABLE IF EXISTS stg_keepers_stats;
CREATE TABLE stg_keepers_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    `Rk` SMALLINT, `Player` VARCHAR(100), `Nation` VARCHAR(10), `Pos` VARCHAR(10),
    `Squad` VARCHAR(50), `Age` SMALLINT, `Born` SMALLINT, `Playing_Time_MP` SMALLINT,
    `Playing_Time_Starts` SMALLINT, `Playing_Time_Min` SMALLINT, `Playing_Time_90s` DECIMAL(8,2), `Performance_GA` SMALLINT,
    `Performance_GA90` DECIMAL(8,2), `Performance_SoTA` SMALLINT, `Performance_Saves` SMALLINT, `Performance_Save_Pct` DECIMAL(8,2),
    `Performance_W` SMALLINT, `Performance_D` SMALLINT, `Performance_L` SMALLINT, `Performance_CS` SMALLINT,
    `Performance_CS_Pct` DECIMAL(8,2), `Penalty_Kicks_PKatt` SMALLINT, `Penalty_Kicks_PKA` SMALLINT, `Penalty_Kicks_PKsv` SMALLINT,
    `Penalty_Kicks_PKm` SMALLINT, `Penalty_Kicks_Save_Pct` DECIMAL(8,2), `Season` VARCHAR(9),
    KEY idx_season (`Season`),
    KEY idx_squad (`Squad`)
) CHARACTER SET utf8mb4;

LOAD DATA LOCAL INFILE 'C:/Users/Nabel/Downloads/scripts/data/epl_keepers_stats_2021_2026.csv'
INTO TABLE stg_keepers_stats CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\r\n'
IGNORE 1 LINES
(@c1, @c2, @c3, @c4, @c5, @c6, @c7, @c8, @c9, @c10, @c11, @c12,
 @c13, @c14, @c15, @c16, @c17, @c18, @c19, @c20, @c21, @c22, @c23, @c24,
 @c25, @c26, @dummy, @c28)
SET
    `Rk` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c1), '')), `Player` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c2), '')),
    `Nation` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c3), '')), `Pos` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c4), '')),
    `Squad` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c5), '')), `Age` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c6), '')),
    `Born` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c7), '')), `Playing_Time_MP` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c8), '')),
    `Playing_Time_Starts` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c9), '')), `Playing_Time_Min` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c10), '')),
    `Playing_Time_90s` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c11), '')), `Performance_GA` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c12), '')),
    `Performance_GA90` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c13), '')), `Performance_SoTA` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c14), '')),
    `Performance_Saves` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c15), '')), `Performance_Save_Pct` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c16), '')),
    `Performance_W` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c17), '')), `Performance_D` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c18), '')),
    `Performance_L` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c19), '')), `Performance_CS` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c20), '')),
    `Performance_CS_Pct` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c21), '')), `Penalty_Kicks_PKatt` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c22), '')),
    `Penalty_Kicks_PKA` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c23), '')), `Penalty_Kicks_PKsv` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c24), '')),
    `Penalty_Kicks_PKm` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c25), '')), `Penalty_Kicks_Save_Pct` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c26), '')),
    `Season` = IF(@c1 = 'Rk', NULL, NULLIF(TRIM(@c28), ''));
DELETE FROM stg_keepers_stats WHERE id > 0 AND `Rk` IS NULL;

-- ---------------------------------------------------------------------
--  1b) Load checks (row counts, dates, duplicated headers)
-- ---------------------------------------------------------------------
INSERT INTO tmp_checks (check_name, actual, expected)
SELECT '[1] rows: stg_matches', COUNT(*), 1900 FROM stg_matches
UNION ALL SELECT '[1] rows: stg_rank_overall', COUNT(*), 100 FROM stg_rank_overall
UNION ALL SELECT '[1] rows: stg_rank_home_away', COUNT(*), 100 FROM stg_rank_home_away
UNION ALL SELECT '[1] rows: stg_squad_stats', COUNT(*), 100 FROM stg_squad_stats
UNION ALL SELECT '[1] rows: stg_squad_shooting', COUNT(*), 100 FROM stg_squad_shooting
UNION ALL SELECT '[1] rows: stg_squad_goalkeeping', COUNT(*), 100 FROM stg_squad_goalkeeping
UNION ALL SELECT '[1] rows: stg_squad_misc', COUNT(*), 100 FROM stg_squad_misc
UNION ALL SELECT '[1] rows: stg_squad_playingtime', COUNT(*), 100 FROM stg_squad_playingtime
UNION ALL SELECT '[1] rows: stg_opponent_stats', COUNT(*), 100 FROM stg_opponent_stats
UNION ALL SELECT '[1] rows: stg_opponent_shooting', COUNT(*), 100 FROM stg_opponent_shooting
UNION ALL SELECT '[1] rows: stg_opponent_goalkeeping', COUNT(*), 100 FROM stg_opponent_goalkeeping
UNION ALL SELECT '[1] rows: stg_opponent_misc', COUNT(*), 100 FROM stg_opponent_misc
UNION ALL SELECT '[1] rows: stg_opponent_playingtime', COUNT(*), 100 FROM stg_opponent_playingtime
UNION ALL SELECT '[1] rows: stg_players_stats', COUNT(*), 2820 FROM stg_players_stats
UNION ALL SELECT '[1] rows: stg_players_shooting', COUNT(*), 2820 FROM stg_players_shooting
UNION ALL SELECT '[1] rows: stg_keepers_stats', COUNT(*), 205 FROM stg_keepers_stats
UNION ALL SELECT '[1] matches: NULL dates', COUNT(*), 0 FROM stg_matches WHERE `Date` IS NULL
UNION ALL SELECT '[1] matches: first date', CAST(DATE_FORMAT(MIN(`Date`), '%Y%m%d') AS UNSIGNED), 20210813 FROM stg_matches
UNION ALL SELECT '[1] matches: last date', CAST(DATE_FORMAT(MAX(`Date`), '%Y%m%d') AS UNSIGNED), 20260524 FROM stg_matches
UNION ALL SELECT '[1] stg_players_stats: header rows left', COUNT(*), 0 FROM stg_players_stats WHERE `Player` = 'Player' OR `Rk` IS NULL
UNION ALL SELECT '[1] stg_players_shooting: header rows left', COUNT(*), 0 FROM stg_players_shooting WHERE `Player` = 'Player' OR `Rk` IS NULL
UNION ALL SELECT '[1] stg_keepers_stats: header rows left', COUNT(*), 0 FROM stg_keepers_stats WHERE `Player` = 'Player' OR `Rk` IS NULL
UNION ALL SELECT '[1] stg_opponent_stats: rows without vs prefix', COUNT(*), 0 FROM stg_opponent_stats WHERE `Squad` NOT LIKE 'vs %'
UNION ALL SELECT '[1] stg_opponent_shooting: rows without vs prefix', COUNT(*), 0 FROM stg_opponent_shooting WHERE `Squad` NOT LIKE 'vs %'
UNION ALL SELECT '[1] stg_opponent_goalkeeping: rows without vs prefix', COUNT(*), 0 FROM stg_opponent_goalkeeping WHERE `Squad` NOT LIKE 'vs %'
UNION ALL SELECT '[1] stg_opponent_misc: rows without vs prefix', COUNT(*), 0 FROM stg_opponent_misc WHERE `Squad` NOT LIKE 'vs %'
UNION ALL SELECT '[1] stg_opponent_playingtime: rows without vs prefix', COUNT(*), 0 FROM stg_opponent_playingtime WHERE `Squad` NOT LIKE 'vs %';

-- ---------------------------------------------------------------------
--  2) Raw data checks (no changes to data). Expected values come from the original CSVs.
-- ---------------------------------------------------------------------
INSERT INTO tmp_checks (check_name, actual, expected)
-- matches
SELECT '[2] matches: seasons without 380 matches',
       (SELECT COUNT(*) FROM (SELECT Season FROM stg_matches GROUP BY Season HAVING COUNT(*) <> 380) x), 0
UNION ALL SELECT '[2] matches: seasons without 20 teams',
       (SELECT COUNT(*) FROM (SELECT Season FROM (SELECT Season, HomeTeam AS t FROM stg_matches UNION SELECT Season, AwayTeam FROM stg_matches) u
                              GROUP BY Season HAVING COUNT(*) <> 20) x), 0
UNION ALL SELECT '[2] matches: distinct seasons', (SELECT COUNT(DISTINCT Season) FROM stg_matches), 5
UNION ALL SELECT '[2] matches: NULL in key columns',
       (SELECT COUNT(*) FROM stg_matches WHERE `Date` IS NULL OR HomeTeam IS NULL OR AwayTeam IS NULL OR FTHG IS NULL
                OR FTAG IS NULL OR FTR IS NULL OR HTR IS NULL OR Referee IS NULL), 0
UNION ALL SELECT '[2] matches: FTR does not match the goals',
       (SELECT COUNT(*) FROM stg_matches WHERE FTR <> CASE WHEN FTHG > FTAG THEN 'H' WHEN FTHG < FTAG THEN 'A' ELSE 'D' END), 0
UNION ALL SELECT '[2] matches: distinct referees (after TRIM)', (SELECT COUNT(DISTINCT Referee) FROM stg_matches), 39
UNION ALL SELECT '[2] matches: J Gillett matches', (SELECT COUNT(*) FROM stg_matches WHERE Referee = 'J Gillett'), 85
-- team names
UNION ALL SELECT '[2] teams in matches', (SELECT COUNT(*) FROM (SELECT HomeTeam FROM stg_matches UNION SELECT AwayTeam FROM stg_matches) x), 27
UNION ALL SELECT '[2] teams in rank_overall', (SELECT COUNT(DISTINCT Squad) FROM stg_rank_overall), 27
UNION ALL SELECT '[2] matches names missing in rank_overall (known 8)',
       (SELECT COUNT(*) FROM (SELECT HomeTeam AS n FROM stg_matches UNION SELECT AwayTeam FROM stg_matches) x
        WHERE n NOT IN (SELECT Squad FROM stg_rank_overall)), 8
UNION ALL SELECT '[2] squad/player files: names not in rank_overall',
       (SELECT COUNT(*) FROM (SELECT Squad AS n FROM stg_rank_home_away UNION SELECT Squad AS n FROM stg_squad_stats UNION SELECT Squad AS n FROM stg_squad_shooting UNION SELECT Squad AS n FROM stg_squad_goalkeeping UNION SELECT Squad AS n FROM stg_squad_misc UNION SELECT Squad AS n FROM stg_squad_playingtime UNION SELECT Squad AS n FROM stg_players_stats UNION SELECT Squad AS n FROM stg_players_shooting UNION SELECT Squad AS n FROM stg_keepers_stats) x WHERE n NOT IN (SELECT Squad FROM stg_rank_overall)), 0
UNION ALL SELECT '[2] opponent files: Team not in rank_overall',
       (SELECT COUNT(*) FROM (SELECT Team AS n FROM stg_opponent_stats UNION SELECT Team AS n FROM stg_opponent_shooting UNION SELECT Team AS n FROM stg_opponent_goalkeeping UNION SELECT Team AS n FROM stg_opponent_misc UNION SELECT Team AS n FROM stg_opponent_playingtime) x WHERE n NOT IN (SELECT Squad FROM stg_rank_overall)), 0
-- players
UNION ALL SELECT '[2] players_stats: duplicate keys',
       (SELECT COUNT(*) FROM (SELECT 1 FROM stg_players_stats GROUP BY Player, Born, Squad, Season HAVING COUNT(*) > 1) d), 0
UNION ALL SELECT '[2] players: player-seasons with 2 teams (transfers)',
       (SELECT COUNT(*) FROM (SELECT 1 FROM stg_players_stats GROUP BY Player, Born, Season HAVING COUNT(*) > 1) d), 60
UNION ALL SELECT '[2] players: distinct (player, born)',
       (SELECT COUNT(*) FROM (SELECT 1 FROM stg_players_stats GROUP BY Player, Born) d), 1247
UNION ALL SELECT '[2] players: one nation per player',
       (SELECT COUNT(*) FROM (SELECT 1 FROM stg_players_stats WHERE Nation IS NOT NULL GROUP BY Player, Born HAVING COUNT(DISTINCT Nation) > 1) d), 0
UNION ALL SELECT '[2] players_shooting rows with no match in players_stats',
       (SELECT COUNT(*) FROM stg_players_shooting sh LEFT JOIN stg_players_stats ps
               ON ps.Player = sh.Player AND ps.Born <=> sh.Born AND ps.Squad = sh.Squad AND ps.Season = sh.Season WHERE ps.id IS NULL), 0
UNION ALL SELECT '[2] keepers rows with no match in players_stats',
       (SELECT COUNT(*) FROM stg_keepers_stats k LEFT JOIN stg_players_stats ps
               ON ps.Player = k.Player AND ps.Born <=> k.Born AND ps.Squad = k.Squad AND ps.Season = k.Season WHERE ps.id IS NULL), 0
UNION ALL SELECT '[2] players_stats: Born is NULL', (SELECT COUNT(*) FROM stg_players_stats WHERE Born IS NULL), 1
UNION ALL SELECT '[2] players_stats: Age is NULL', (SELECT COUNT(*) FROM stg_players_stats WHERE Age IS NULL), 1
UNION ALL SELECT '[2] players_stats: Nation is NULL', (SELECT COUNT(*) FROM stg_players_stats WHERE Nation IS NULL), 3
-- standings, home/away, opponents
UNION ALL SELECT '[2] seasons where match goals <> standings GF',
       (SELECT COUNT(*) FROM (SELECT m.Season FROM (SELECT Season, SUM(FTHG + FTAG) AS g FROM stg_matches GROUP BY Season) m
                              JOIN (SELECT Season, SUM(GF) AS g FROM stg_rank_overall GROUP BY Season) r ON r.Season = m.Season
                              WHERE m.g <> r.g) x), 0
UNION ALL SELECT '[2] teams where Pts <> Home_Pts + Away_Pts (2 point deductions)',
       (SELECT COUNT(*) FROM stg_rank_overall o JOIN stg_rank_home_away h ON h.Squad = o.Squad AND h.Season = o.Season
        WHERE o.Pts <> h.Home_Pts + h.Away_Pts), 2
UNION ALL SELECT '[2] teams where GF <> Home_GF + Away_GF',
       (SELECT COUNT(*) FROM stg_rank_overall o JOIN stg_rank_home_away h ON h.Squad = o.Squad AND h.Season = o.Season
        WHERE o.GF <> h.Home_GF + h.Away_GF), 0
UNION ALL SELECT '[2] rows with a deduction note in Notes', (SELECT COUNT(*) FROM stg_rank_overall WHERE Notes LIKE '%deduction%'), 2
UNION ALL SELECT '[2] team-seasons: opponent goals + own goals = GA',
       (SELECT COUNT(*) FROM stg_opponent_stats o JOIN stg_rank_overall r ON r.Squad = o.Team AND r.Season = o.Season
                         JOIN stg_squad_misc m ON m.Squad = o.Team AND m.Season = o.Season
        WHERE o.Performance_Gls + m.Performance_OG = r.GA), 100
UNION ALL SELECT '[2] Top_Team_Scorer rows with " - "', (SELECT COUNT(*) FROM stg_rank_overall WHERE Top_Team_Scorer LIKE '% - %'), 100
UNION ALL SELECT '[2] Top_Team_Scorer rows with tied scorers', (SELECT COUNT(*) FROM stg_rank_overall WHERE Top_Team_Scorer LIKE '%,%'), 12
UNION ALL SELECT '[2] squad/opponent tables with duplicate (team, season)',
       (SELECT COUNT(*) FROM (SELECT 1 FROM stg_squad_stats GROUP BY Squad, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_squad_shooting GROUP BY Squad, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_squad_goalkeeping GROUP BY Squad, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_squad_misc GROUP BY Squad, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_squad_playingtime GROUP BY Squad, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_opponent_stats GROUP BY Team, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_opponent_shooting GROUP BY Team, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_opponent_goalkeeping GROUP BY Team, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_opponent_misc GROUP BY Team, Season HAVING COUNT(*) > 1
        UNION ALL SELECT 1 FROM stg_opponent_playingtime GROUP BY Team, Season HAVING COUNT(*) > 1) d), 0;

-- ---------------------------------------------------------------------
--  3) Dimensions (5 tables)
--     Numeric keys *_id. Expected rows: 1, 5, 39, 27, 1247.
-- ---------------------------------------------------------------------

-- Drop everything built after staging (children first because of FKs), then rebuild
DROP VIEW IF EXISTS v_team_match;
DROP TABLE IF EXISTS fact_player_goalkeeping, fact_player_season, fact_team_goalkeeping,
                     fact_team_season_stats, fact_team_home_away, fact_standings, fact_matches;
DROP TABLE IF EXISTS dim_player, dim_referee, dim_team, dim_season, dim_league;

CREATE TABLE dim_league (
    league_id INT AUTO_INCREMENT NOT NULL,
    league_code VARCHAR(5),
    league_name VARCHAR(50),
    country VARCHAR(50),
    PRIMARY KEY (league_id),
    UNIQUE KEY uq_league_code (league_code)
) CHARACTER SET utf8mb4;

-- League name and country are not in the data, so we write them ourselves
INSERT INTO dim_league (league_code, league_name, country)
SELECT DISTINCT League, 'Premier League', 'England' FROM stg_matches;

CREATE TABLE dim_season (
    season_id INT AUTO_INCREMENT NOT NULL,
    season_label VARCHAR(9),
    PRIMARY KEY (season_id),
    UNIQUE KEY uq_season_label (season_label)
) CHARACTER SET utf8mb4;

INSERT INTO dim_season (season_label)
SELECT DISTINCT Season FROM stg_matches ORDER BY Season;

CREATE TABLE dim_referee (
    referee_id INT AUTO_INCREMENT NOT NULL,
    referee_name VARCHAR(50),
    PRIMARY KEY (referee_id),
    UNIQUE KEY uq_referee_name (referee_name)
) CHARACTER SET utf8mb4;

-- TRIM in staging merged 'J Gillett ' with 'J Gillett' (39 referees)
INSERT INTO dim_referee (referee_name)
SELECT DISTINCT Referee FROM stg_matches WHERE Referee IS NOT NULL ORDER BY Referee;

CREATE TABLE dim_team (
    team_id INT AUTO_INCREMENT NOT NULL,
    team_name VARCHAR(50) NOT NULL,
    matches_name VARCHAR(50),
    PRIMARY KEY (team_id),
    UNIQUE KEY uq_team_name (team_name),
    UNIQUE KEY uq_matches_name (matches_name)
) CHARACTER SET utf8mb4;

-- team_name = name used in all files. matches_name = name used in Matches.csv (only 8 teams differ)
INSERT INTO dim_team (team_name, matches_name)
SELECT r.Squad, COALESCE(m.matches_name, r.Squad)
FROM (SELECT DISTINCT Squad FROM stg_rank_overall) r
LEFT JOIN (
    SELECT 'Ipswich Town'    AS team_name, 'Ipswich'       AS matches_name
    UNION ALL SELECT 'Leeds United',    'Leeds'
    UNION ALL SELECT 'Leicester City',  'Leicester'
    UNION ALL SELECT 'Luton Town',      'Luton'
    UNION ALL SELECT 'Manchester City', 'Man City'
    UNION ALL SELECT 'Manchester Utd',  'Man United'
    UNION ALL SELECT 'Norwich City',    'Norwich'
    UNION ALL SELECT 'Nottingham',      'Nott''m Forest'
) m ON m.team_name = r.Squad
ORDER BY r.Squad;

CREATE TABLE dim_player (
    player_id INT AUTO_INCREMENT NOT NULL,
    player_name VARCHAR(100) NOT NULL,
    born INT,
    nation VARCHAR(10),
    PRIMARY KEY (player_id),
    UNIQUE KEY uq_player (player_name, born)
) CHARACTER SET utf8mb4;

-- A player = name + birth year (1247 players). GROUP BY so a transferred player appears once.
-- nation: keep the uppercase code only ('eng ENG' -> 'ENG')
INSERT INTO dim_player (player_name, born, nation)
SELECT Player, Born, SUBSTRING_INDEX(MAX(Nation), ' ', -1)
FROM stg_players_stats
GROUP BY Player, Born
ORDER BY Player, Born;

-- ---------------------------------------------------------------------
--  4) Facts (7 tables)
--     Team / season / player names are converted to ids from the dimensions.
-- ---------------------------------------------------------------------

-- Every join to a dimension is a LEFT JOIN on purpose: an unmatched name becomes NULL,
-- the key column is NOT NULL, so (in strict mode) the INSERT fails instead of hiding the problem.

-- fact_matches: one row per match. Teams join to dim_team.matches_name
CREATE TABLE fact_matches (
    match_id INT NOT NULL,
    league_id INT NOT NULL,
    season_id INT NOT NULL,
    home_team_id INT NOT NULL,
    away_team_id INT NOT NULL,
    referee_id INT NOT NULL,
    match_date DATE,
    kickoff_time TIME,
    home_goals INT,
    away_goals INT,
    result CHAR(1),
    ht_home_goals INT,
    ht_away_goals INT,
    ht_result CHAR(1),
    home_shots INT,
    away_shots INT,
    home_shots_on_target INT,
    away_shots_on_target INT,
    home_fouls INT,
    away_fouls INT,
    home_corners INT,
    away_corners INT,
    home_yellow INT,
    away_yellow INT,
    home_red INT,
    away_red INT,
    PRIMARY KEY (match_id)
) CHARACTER SET utf8mb4;

INSERT INTO fact_matches (match_id, league_id, season_id, home_team_id, away_team_id, referee_id, match_date, kickoff_time, home_goals, away_goals, result, ht_home_goals, ht_away_goals, ht_result, home_shots, away_shots, home_shots_on_target, away_shots_on_target, home_fouls, away_fouls, home_corners, away_corners, home_yellow, away_yellow, home_red, away_red)
SELECT m.match_id, l.league_id, s.season_id, h.team_id, a.team_id, r.referee_id, m.`Date`, m.`Time`, m.`FTHG`, m.`FTAG`, m.`FTR`, m.`HTHG`, m.`HTAG`, m.`HTR`, m.`HS`, m.`AS`, m.`HST`, m.`AST`, m.`HF`, m.`AF`, m.`HC`, m.`AC`, m.`HY`, m.`AY`, m.`HR`, m.`AR`
FROM stg_matches m
LEFT JOIN dim_league  l ON l.league_code  = m.League
LEFT JOIN dim_season  s ON s.season_label = m.Season
LEFT JOIN dim_team    h ON h.matches_name = m.HomeTeam
LEFT JOIN dim_team    a ON a.matches_name = m.AwayTeam
LEFT JOIN dim_referee r ON r.referee_name = m.Referee
ORDER BY m.match_id;

-- fact_standings: points = official points (includes the Everton and Nottingham deductions in 2023-24)
CREATE TABLE fact_standings (
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    league_id INT NOT NULL,
    league_rank INT,
    matches_played INT,
    won INT,
    drawn INT,
    lost INT,
    goals_for INT,
    goals_against INT,
    goal_diff INT,
    points INT,
    points_per_match DECIMAL(4,2),
    attendance INT,
    scorer_name VARCHAR(100),
    scorer_goals INT,
    goalkeeper VARCHAR(100),
    notes VARCHAR(100),
    PRIMARY KEY (team_id, season_id)
) CHARACTER SET utf8mb4;

-- Top_Team_Scorer looks like 'Kevin De Bruyne - 15': name before the last ' - ', goals after it.
-- 12 rows have more than one scorer (tie). For exact scorers use fact_player_season.
INSERT INTO fact_standings (team_id, season_id, league_id, league_rank, matches_played, won, drawn, lost, goals_for, goals_against, goal_diff, points, points_per_match, attendance, scorer_name, scorer_goals, goalkeeper, notes)
SELECT t.team_id, s.season_id, (SELECT league_id FROM dim_league WHERE league_code = 'E0'), r.`Rk`, r.`MP`, r.`W`, r.`D`, r.`L`, r.`GF`, r.`GA`, r.`GD`, r.`Pts`, r.`Pts_per_MP`, r.`Attendance`, TRIM(SUBSTRING(r.Top_Team_Scorer, 1, CHAR_LENGTH(r.Top_Team_Scorer) - CHAR_LENGTH(SUBSTRING_INDEX(r.Top_Team_Scorer, ' - ', -1)) - 3)), CAST(SUBSTRING_INDEX(r.Top_Team_Scorer, ' - ', -1) AS UNSIGNED), r.`Goalkeeper`, r.`Notes`
FROM stg_rank_overall r
LEFT JOIN dim_team   t ON t.team_name    = r.Squad
LEFT JOIN dim_season s ON s.season_label = r.Season;

-- fact_team_home_away: the source table is wide (Home_* and Away_*), so we turn it into 2 rows per team with UNION ALL
CREATE TABLE fact_team_home_away (
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    venue VARCHAR(4) NOT NULL,
    league_id INT NOT NULL,
    matches_played INT,
    won INT,
    drawn INT,
    lost INT,
    goals_for INT,
    goals_against INT,
    goal_diff INT,
    points INT,
    points_per_match DECIMAL(4,2),
    PRIMARY KEY (team_id, season_id, venue)
) CHARACTER SET utf8mb4;

INSERT INTO fact_team_home_away (team_id, season_id, venue, league_id, matches_played, won, drawn, lost, goals_for, goals_against, goal_diff, points, points_per_match)
SELECT t.team_id, s.season_id, 'Home', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), h.`Home_MP`, h.`Home_W`, h.`Home_D`, h.`Home_L`, h.`Home_GF`, h.`Home_GA`, h.`Home_GD`, h.`Home_Pts`, h.`Home_Pts_per_MP`
FROM stg_rank_home_away h
LEFT JOIN dim_team t ON t.team_name = h.Squad
LEFT JOIN dim_season s ON s.season_label = h.Season
UNION ALL
SELECT t.team_id, s.season_id, 'Away', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), h.`Away_MP`, h.`Away_W`, h.`Away_D`, h.`Away_L`, h.`Away_GF`, h.`Away_GA`, h.`Away_GD`, h.`Away_Pts`, h.`Away_Pts_per_MP`
FROM stg_rank_home_away h
LEFT JOIN dim_team t ON t.team_name = h.Squad
LEFT JOIN dim_season s ON s.season_label = h.Season;

-- fact_team_season_stats: perspective = 'Team' (team's own stats) or 'Opponent' (what opponents did against the team).
-- 4 team files merge into one row; same for opponents. Opponent files join on the Team column (no 'vs ').
-- 'goals' in Opponent rows = opponent goals without own goals. For official GA use fact_standings.goals_against
CREATE TABLE fact_team_season_stats (
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    perspective VARCHAR(8) NOT NULL,
    league_id INT NOT NULL,
    players_used INT,
    avg_age DECIMAL(4,1),
    possession DECIMAL(5,2),
    matches_played INT,
    starts INT,
    minutes INT,
    nineties DECIMAL(6,1),
    goals INT,
    assists INT,
    goals_plus_assists INT,
    non_pen_goals INT,
    pens_scored INT,
    pens_attempted INT,
    yellow_cards INT,
    red_cards INT,
    goals_per90 DECIMAL(6,2),
    assists_per90 DECIMAL(6,2),
    goals_plus_assists_per90 DECIMAL(6,2),
    non_pen_goals_per90 DECIMAL(6,2),
    non_pen_goals_plus_assists_per90 DECIMAL(6,2),
    shots INT,
    shots_on_target INT,
    shots_on_target_pct DECIMAL(5,2),
    shots_per90 DECIMAL(6,2),
    shots_on_target_per90 DECIMAL(6,2),
    goals_per_shot DECIMAL(6,3),
    goals_per_shot_on_target DECIMAL(6,3),
    second_yellow_cards INT,
    fouls_committed INT,
    fouls_drawn INT,
    offsides INT,
    crosses INT,
    interceptions INT,
    tackles_won INT,
    pens_won INT,
    pens_conceded INT,
    own_goals INT,
    minutes_per_match DECIMAL(6,1),
    minutes_pct DECIMAL(5,1),
    minutes_per_start DECIMAL(6,1),
    complete_matches_started INT,
    sub_appearances INT,
    minutes_per_sub DECIMAL(6,1),
    unused_sub_count INT,
    team_points_per_match DECIMAL(4,2),
    goals_scored_on_pitch INT,
    goals_conceded_on_pitch INT,
    goal_diff_on_pitch INT,
    goal_diff_on_pitch_per90 DECIMAL(6,2),
    PRIMARY KEY (team_id, season_id, perspective)
) CHARACTER SET utf8mb4;

INSERT INTO fact_team_season_stats (team_id, season_id, perspective, league_id, players_used, avg_age, possession, matches_played, starts, minutes, nineties, goals, assists, goals_plus_assists, non_pen_goals, pens_scored, pens_attempted, yellow_cards, red_cards, goals_per90, assists_per90, goals_plus_assists_per90, non_pen_goals_per90, non_pen_goals_plus_assists_per90, shots, shots_on_target, shots_on_target_pct, shots_per90, shots_on_target_per90, goals_per_shot, goals_per_shot_on_target, second_yellow_cards, fouls_committed, fouls_drawn, offsides, crosses, interceptions, tackles_won, pens_won, pens_conceded, own_goals, minutes_per_match, minutes_pct, minutes_per_start, complete_matches_started, sub_appearances, minutes_per_sub, unused_sub_count, team_points_per_match, goals_scored_on_pitch, goals_conceded_on_pitch, goal_diff_on_pitch, goal_diff_on_pitch_per90)
SELECT t.team_id, s.season_id, 'Team', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), st.`Num_Players`, st.`Age`, st.`Poss`, st.`Playing_Time_MP`, st.`Playing_Time_Starts`, st.`Playing_Time_Min`, st.`Playing_Time_90s`, st.`Performance_Gls`, st.`Performance_Ast`, st.`Performance_G_plus_A`, st.`Performance_G_minus_PK`, st.`Performance_PK`, st.`Performance_PKatt`, st.`Performance_CrdY`, st.`Performance_CrdR`, st.`Per90_Gls`, st.`Per90_Ast`, st.`Per90_G_plus_A`, st.`Per90_G_minus_PK`, st.`Per90_G_plus_A_minus_PK`, sh.`Standard_Sh`, sh.`Standard_SoT`, sh.`Standard_SoT_Pct`, sh.`Standard_Sh_per_90`, sh.`Standard_SoT_per_90`, sh.`Standard_G_per_Sh`, sh.`Standard_G_per_SoT`, mi.`Performance_2CrdY`, mi.`Performance_Fls`, mi.`Performance_Fld`, mi.`Performance_Off`, mi.`Performance_Crs`, mi.`Performance_Int`, mi.`Performance_TklW`, mi.`Performance_PKwon`, mi.`Performance_PKcon`, mi.`Performance_OG`, pt.`Playing_Time_Mn_per_MP`, pt.`Playing_Time_Min_Pct`, pt.`Starts_Mn_per_Start`, pt.`Starts_Compl`, pt.`Subs`, pt.`Subs_Mn_per_Sub`, pt.`Subs_unSub`, pt.`Team_Success_PPM`, pt.`Team_Success_onG`, pt.`Team_Success_onGA`, pt.`Team_Success_Plus_Minus`, pt.`Team_Success_Plus_Minus90`
FROM stg_squad_stats st
JOIN stg_squad_shooting sh ON sh.Squad = st.Squad AND sh.Season = st.Season
JOIN stg_squad_misc mi ON mi.Squad = st.Squad AND mi.Season = st.Season
JOIN stg_squad_playingtime pt ON pt.Squad = st.Squad AND pt.Season = st.Season
LEFT JOIN dim_team t ON t.team_name = st.Squad
LEFT JOIN dim_season s ON s.season_label = st.Season
UNION ALL
SELECT t.team_id, s.season_id, 'Opponent', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), st.`Num_Players`, st.`Age`, st.`Poss`, st.`Playing_Time_MP`, st.`Playing_Time_Starts`, st.`Playing_Time_Min`, st.`Playing_Time_90s`, st.`Performance_Gls`, st.`Performance_Ast`, st.`Performance_G_plus_A`, st.`Performance_G_minus_PK`, st.`Performance_PK`, st.`Performance_PKatt`, st.`Performance_CrdY`, st.`Performance_CrdR`, st.`Per90_Gls`, st.`Per90_Ast`, st.`Per90_G_plus_A`, st.`Per90_G_minus_PK`, st.`Per90_G_plus_A_minus_PK`, sh.`Standard_Sh`, sh.`Standard_SoT`, sh.`Standard_SoT_Pct`, sh.`Standard_Sh_per_90`, sh.`Standard_SoT_per_90`, sh.`Standard_G_per_Sh`, sh.`Standard_G_per_SoT`, mi.`Performance_2CrdY`, mi.`Performance_Fls`, mi.`Performance_Fld`, mi.`Performance_Off`, mi.`Performance_Crs`, mi.`Performance_Int`, mi.`Performance_TklW`, mi.`Performance_PKwon`, mi.`Performance_PKcon`, mi.`Performance_OG`, pt.`Playing_Time_Mn_per_MP`, pt.`Playing_Time_Min_Pct`, pt.`Starts_Mn_per_Start`, pt.`Starts_Compl`, pt.`Subs`, pt.`Subs_Mn_per_Sub`, pt.`Subs_unSub`, pt.`Team_Success_PPM`, pt.`Team_Success_onG`, pt.`Team_Success_onGA`, pt.`Team_Success_Plus_Minus`, pt.`Team_Success_Plus_Minus90`
FROM stg_opponent_stats st
JOIN stg_opponent_shooting sh ON sh.Team = st.Team AND sh.Season = st.Season
JOIN stg_opponent_misc mi ON mi.Team = st.Team AND mi.Season = st.Season
JOIN stg_opponent_playingtime pt ON pt.Team = st.Team AND pt.Season = st.Season
LEFT JOIN dim_team t ON t.team_name = st.Team
LEFT JOIN dim_season s ON s.season_label = st.Season;

-- fact_team_goalkeeping: same perspective idea
CREATE TABLE fact_team_goalkeeping (
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    perspective VARCHAR(8) NOT NULL,
    league_id INT NOT NULL,
    players_used INT,
    matches_played INT,
    starts INT,
    minutes INT,
    nineties DECIMAL(6,1),
    goals_against INT,
    goals_against_per90 DECIMAL(6,2),
    shots_on_target_against INT,
    saves INT,
    save_pct DECIMAL(5,1),
    wins INT,
    draws INT,
    losses INT,
    clean_sheets INT,
    clean_sheet_pct DECIMAL(5,1),
    pk_attempts_faced INT,
    pk_goals_allowed INT,
    pk_saved INT,
    pk_missed INT,
    pk_save_pct DECIMAL(5,1),
    PRIMARY KEY (team_id, season_id, perspective)
) CHARACTER SET utf8mb4;

INSERT INTO fact_team_goalkeeping (team_id, season_id, perspective, league_id, players_used, matches_played, starts, minutes, nineties, goals_against, goals_against_per90, shots_on_target_against, saves, save_pct, wins, draws, losses, clean_sheets, clean_sheet_pct, pk_attempts_faced, pk_goals_allowed, pk_saved, pk_missed, pk_save_pct)
SELECT t.team_id, s.season_id, 'Team', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), g.`Num_Players`, g.`Playing_Time_MP`, g.`Playing_Time_Starts`, g.`Playing_Time_Min`, g.`Playing_Time_90s`, g.`Performance_GA`, g.`Performance_GA90`, g.`Performance_SoTA`, g.`Performance_Saves`, g.`Performance_Save_Pct`, g.`Performance_W`, g.`Performance_D`, g.`Performance_L`, g.`Performance_CS`, g.`Performance_CS_Pct`, g.`Penalty_Kicks_PKatt`, g.`Penalty_Kicks_PKA`, g.`Penalty_Kicks_PKsv`, g.`Penalty_Kicks_PKm`, g.`Penalty_Kicks_Save_Pct`
FROM stg_squad_goalkeeping g
LEFT JOIN dim_team t ON t.team_name = g.Squad
LEFT JOIN dim_season s ON s.season_label = g.Season
UNION ALL
SELECT t.team_id, s.season_id, 'Opponent', (SELECT league_id FROM dim_league WHERE league_code = 'E0'), g.`Num_Players`, g.`Playing_Time_MP`, g.`Playing_Time_Starts`, g.`Playing_Time_Min`, g.`Playing_Time_90s`, g.`Performance_GA`, g.`Performance_GA90`, g.`Performance_SoTA`, g.`Performance_Saves`, g.`Performance_Save_Pct`, g.`Performance_W`, g.`Performance_D`, g.`Performance_L`, g.`Performance_CS`, g.`Performance_CS_Pct`, g.`Penalty_Kicks_PKatt`, g.`Penalty_Kicks_PKA`, g.`Penalty_Kicks_PKsv`, g.`Penalty_Kicks_PKm`, g.`Penalty_Kicks_Save_Pct`
FROM stg_opponent_goalkeeping g
LEFT JOIN dim_team t ON t.team_name = g.Team
LEFT JOIN dim_season s ON s.season_label = g.Season;

-- fact_player_season: team_id is part of the key (60 player-seasons moved between two teams).
-- Stats and shooting files are joined on (player + birth year + team + season). <=> handles NULL (one player has an empty Born).
CREATE TABLE fact_player_season (
    player_id INT NOT NULL,
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    league_id INT NOT NULL,
    position VARCHAR(10),
    age INT,
    matches_played INT,
    starts INT,
    minutes INT,
    nineties DECIMAL(6,1),
    goals INT,
    assists INT,
    goals_plus_assists INT,
    non_pen_goals INT,
    pens_scored INT,
    pens_attempted INT,
    yellow_cards INT,
    red_cards INT,
    goals_per90 DECIMAL(6,2),
    assists_per90 DECIMAL(6,2),
    goals_plus_assists_per90 DECIMAL(6,2),
    non_pen_goals_per90 DECIMAL(6,2),
    non_pen_goals_plus_assists_per90 DECIMAL(6,2),
    shots INT,
    shots_on_target INT,
    shots_on_target_pct DECIMAL(5,2),
    shots_per90 DECIMAL(6,2),
    shots_on_target_per90 DECIMAL(6,2),
    goals_per_shot DECIMAL(6,3),
    goals_per_shot_on_target DECIMAL(6,3),
    PRIMARY KEY (player_id, team_id, season_id)
) CHARACTER SET utf8mb4;

INSERT INTO fact_player_season (player_id, team_id, season_id, league_id, position, age, matches_played, starts, minutes, nineties, goals, assists, goals_plus_assists, non_pen_goals, pens_scored, pens_attempted, yellow_cards, red_cards, goals_per90, assists_per90, goals_plus_assists_per90, non_pen_goals_per90, non_pen_goals_plus_assists_per90, shots, shots_on_target, shots_on_target_pct, shots_per90, shots_on_target_per90, goals_per_shot, goals_per_shot_on_target)
SELECT p.player_id, t.team_id, s.season_id, (SELECT league_id FROM dim_league WHERE league_code = 'E0'), ps.`Pos`, ps.`Age`, ps.`Playing_Time_MP`, ps.`Playing_Time_Starts`, ps.`Playing_Time_Min`, ps.`Playing_Time_90s`, ps.`Performance_Gls`, ps.`Performance_Ast`, ps.`Performance_G_plus_A`, ps.`Performance_G_minus_PK`, ps.`Performance_PK`, ps.`Performance_PKatt`, ps.`Performance_CrdY`, ps.`Performance_CrdR`, ps.`Per90_Gls`, ps.`Per90_Ast`, ps.`Per90_G_plus_A`, ps.`Per90_G_minus_PK`, ps.`Per90_G_plus_A_minus_PK`, sh.`Standard_Sh`, sh.`Standard_SoT`, sh.`Standard_SoT_Pct`, sh.`Standard_Sh_per_90`, sh.`Standard_SoT_per_90`, sh.`Standard_G_per_Sh`, sh.`Standard_G_per_SoT`
FROM stg_players_stats ps
JOIN stg_players_shooting sh ON sh.Player = ps.Player AND sh.Born <=> ps.Born
                            AND sh.Squad = ps.Squad AND sh.Season = ps.Season
LEFT JOIN dim_player p ON p.player_name = ps.Player AND p.born <=> ps.Born
LEFT JOIN dim_team   t ON t.team_name    = ps.Squad
LEFT JOIN dim_season s ON s.season_label = ps.Season;

-- fact_player_goalkeeping: goalkeeper x team x season
CREATE TABLE fact_player_goalkeeping (
    player_id INT NOT NULL,
    team_id INT NOT NULL,
    season_id INT NOT NULL,
    league_id INT NOT NULL,
    age INT,
    matches_played INT,
    starts INT,
    minutes INT,
    nineties DECIMAL(6,1),
    goals_against INT,
    goals_against_per90 DECIMAL(6,2),
    shots_on_target_against INT,
    saves INT,
    save_pct DECIMAL(5,1),
    wins INT,
    draws INT,
    losses INT,
    clean_sheets INT,
    clean_sheet_pct DECIMAL(5,1),
    pk_attempts_faced INT,
    pk_goals_allowed INT,
    pk_saved INT,
    pk_missed INT,
    pk_save_pct DECIMAL(5,1),
    PRIMARY KEY (player_id, team_id, season_id)
) CHARACTER SET utf8mb4;

INSERT INTO fact_player_goalkeeping (player_id, team_id, season_id, league_id, age, matches_played, starts, minutes, nineties, goals_against, goals_against_per90, shots_on_target_against, saves, save_pct, wins, draws, losses, clean_sheets, clean_sheet_pct, pk_attempts_faced, pk_goals_allowed, pk_saved, pk_missed, pk_save_pct)
SELECT p.player_id, t.team_id, s.season_id, (SELECT league_id FROM dim_league WHERE league_code = 'E0'), k.`Age`, k.`Playing_Time_MP`, k.`Playing_Time_Starts`, k.`Playing_Time_Min`, k.`Playing_Time_90s`, k.`Performance_GA`, k.`Performance_GA90`, k.`Performance_SoTA`, k.`Performance_Saves`, k.`Performance_Save_Pct`, k.`Performance_W`, k.`Performance_D`, k.`Performance_L`, k.`Performance_CS`, k.`Performance_CS_Pct`, k.`Penalty_Kicks_PKatt`, k.`Penalty_Kicks_PKA`, k.`Penalty_Kicks_PKsv`, k.`Penalty_Kicks_PKm`, k.`Penalty_Kicks_Save_Pct`
FROM stg_keepers_stats k
LEFT JOIN dim_player p ON p.player_name = k.Player AND p.born <=> k.Born
LEFT JOIN dim_team   t ON t.team_name    = k.Squad
LEFT JOIN dim_season s ON s.season_label = k.Season;

-- ---------------------------------------------------------------------
--  5) View: v_team_match
-- ---------------------------------------------------------------------

DROP VIEW IF EXISTS v_team_match;

-- One row per team per match (3800 = 1900 x 2): first row is the home side (is_home = 1), second is the away side.
-- Purpose: solves the Home/Away problem in Tableau. Count matches with COUNT(DISTINCT match_id), not COUNT(*).
-- opponent_id is a normal column, not a relationship.
-- Points (3/1/0) can differ from official points for Everton and Nottingham (point deductions).
CREATE VIEW v_team_match AS
SELECT match_id, league_id, season_id,
       home_team_id AS team_id, away_team_id AS opponent_id, referee_id, match_date,
       1 AS is_home,
       home_goals AS goals_for, away_goals AS goals_against,
       ht_home_goals AS ht_goals_for, ht_away_goals AS ht_goals_against,
       CASE result WHEN 'H' THEN 'W' WHEN 'D' THEN 'D' ELSE 'L' END AS result,
       CASE result WHEN 'H' THEN 3 WHEN 'D' THEN 1 ELSE 0 END AS points,
       home_shots AS shots_for, away_shots AS shots_against,
       home_shots_on_target AS shots_on_target_for, away_shots_on_target AS shots_on_target_against,
       home_fouls AS fouls_for, away_fouls AS fouls_against,
       home_corners AS corners_for, away_corners AS corners_against,
       home_yellow AS yellow_for, away_yellow AS yellow_against,
       home_red AS red_for, away_red AS red_against
FROM fact_matches
UNION ALL
SELECT match_id, league_id, season_id,
       away_team_id AS team_id, home_team_id AS opponent_id, referee_id, match_date,
       0 AS is_home,
       away_goals AS goals_for, home_goals AS goals_against,
       ht_away_goals AS ht_goals_for, ht_home_goals AS ht_goals_against,
       CASE result WHEN 'A' THEN 'W' WHEN 'D' THEN 'D' ELSE 'L' END AS result,
       CASE result WHEN 'A' THEN 3 WHEN 'D' THEN 1 ELSE 0 END AS points,
       away_shots AS shots_for, home_shots AS shots_against,
       away_shots_on_target AS shots_on_target_for, home_shots_on_target AS shots_on_target_against,
       away_fouls AS fouls_for, home_fouls AS fouls_against,
       away_corners AS corners_for, home_corners AS corners_against,
       away_yellow AS yellow_for, home_yellow AS yellow_against,
       away_red AS red_for, home_red AS red_against
FROM fact_matches;

-- ---------------------------------------------------------------------
--  6) Foreign keys (25, all many-to-one)
-- ---------------------------------------------------------------------

ALTER TABLE fact_matches
    ADD CONSTRAINT fk_fact_matches_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_matches
    ADD CONSTRAINT fk_fact_matches_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_matches
    ADD CONSTRAINT fk_fact_matches_home_team_id FOREIGN KEY (home_team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_matches
    ADD CONSTRAINT fk_fact_matches_away_team_id FOREIGN KEY (away_team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_matches
    ADD CONSTRAINT fk_fact_matches_referee_id FOREIGN KEY (referee_id) REFERENCES dim_referee (referee_id);
ALTER TABLE fact_standings
    ADD CONSTRAINT fk_fact_standings_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_standings
    ADD CONSTRAINT fk_fact_standings_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_standings
    ADD CONSTRAINT fk_fact_standings_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_team_home_away
    ADD CONSTRAINT fk_fact_team_home_away_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_team_home_away
    ADD CONSTRAINT fk_fact_team_home_away_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_team_home_away
    ADD CONSTRAINT fk_fact_team_home_away_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_team_season_stats
    ADD CONSTRAINT fk_fact_team_season_stats_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_team_season_stats
    ADD CONSTRAINT fk_fact_team_season_stats_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_team_season_stats
    ADD CONSTRAINT fk_fact_team_season_stats_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_team_goalkeeping
    ADD CONSTRAINT fk_fact_team_goalkeeping_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_team_goalkeeping
    ADD CONSTRAINT fk_fact_team_goalkeeping_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_team_goalkeeping
    ADD CONSTRAINT fk_fact_team_goalkeeping_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_player_season
    ADD CONSTRAINT fk_fact_player_season_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_player_season
    ADD CONSTRAINT fk_fact_player_season_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_player_season
    ADD CONSTRAINT fk_fact_player_season_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_player_goalkeeping
    ADD CONSTRAINT fk_fact_player_goalkeeping_team_id FOREIGN KEY (team_id) REFERENCES dim_team (team_id);
ALTER TABLE fact_player_goalkeeping
    ADD CONSTRAINT fk_fact_player_goalkeeping_season_id FOREIGN KEY (season_id) REFERENCES dim_season (season_id);
ALTER TABLE fact_player_goalkeeping
    ADD CONSTRAINT fk_fact_player_goalkeeping_league_id FOREIGN KEY (league_id) REFERENCES dim_league (league_id);
ALTER TABLE fact_player_season
    ADD CONSTRAINT fk_fact_player_season_player_id FOREIGN KEY (player_id) REFERENCES dim_player (player_id);
ALTER TABLE fact_player_goalkeeping
    ADD CONSTRAINT fk_fact_player_goalkeeping_player_id FOREIGN KEY (player_id) REFERENCES dim_player (player_id);

-- ---------------------------------------------------------------------
--  7) Model checks: row counts, relationships, consistency between tables
--     (includes the no-truncation checks at the end)
-- ---------------------------------------------------------------------
INSERT INTO tmp_checks (check_name, actual, expected)
SELECT '[7] rows: dim_league', COUNT(*), 1 FROM dim_league
UNION ALL SELECT '[7] rows: dim_season', COUNT(*), 5 FROM dim_season
UNION ALL SELECT '[7] rows: dim_referee', COUNT(*), 39 FROM dim_referee
UNION ALL SELECT '[7] rows: dim_team', COUNT(*), 27 FROM dim_team
UNION ALL SELECT '[7] rows: dim_player', COUNT(*), 1247 FROM dim_player
UNION ALL SELECT '[7] rows: fact_matches', COUNT(*), 1900 FROM fact_matches
UNION ALL SELECT '[7] rows: v_team_match', COUNT(*), 3800 FROM v_team_match
UNION ALL SELECT '[7] rows: fact_standings', COUNT(*), 100 FROM fact_standings
UNION ALL SELECT '[7] rows: fact_team_home_away', COUNT(*), 200 FROM fact_team_home_away
UNION ALL SELECT '[7] rows: fact_team_season_stats', COUNT(*), 200 FROM fact_team_season_stats
UNION ALL SELECT '[7] rows: fact_team_goalkeeping', COUNT(*), 200 FROM fact_team_goalkeeping
UNION ALL SELECT '[7] rows: fact_player_season', COUNT(*), 2820 FROM fact_player_season
UNION ALL SELECT '[7] rows: fact_player_goalkeeping', COUNT(*), 205 FROM fact_player_goalkeeping
-- relationships
UNION ALL SELECT '[7] foreign key constraints', COUNT(*), 25
       FROM information_schema.referential_constraints WHERE constraint_schema = DATABASE()
UNION ALL SELECT '[7] fact_matches: NULL foreign keys', COUNT(*), 0 FROM fact_matches
       WHERE league_id IS NULL OR season_id IS NULL OR home_team_id IS NULL OR away_team_id IS NULL OR referee_id IS NULL
UNION ALL SELECT '[7] fact_player_season: NULL foreign keys', COUNT(*), 0 FROM fact_player_season
       WHERE player_id IS NULL OR team_id IS NULL OR season_id IS NULL
UNION ALL SELECT '[7] dim_team: names that differ from Matches.csv', COUNT(*), 8 FROM dim_team WHERE team_name <> matches_name
-- matches
UNION ALL SELECT '[7] matches: first date', CAST(DATE_FORMAT(MIN(match_date), '%Y%m%d') AS UNSIGNED), 20210813 FROM fact_matches
UNION ALL SELECT '[7] matches: last date', CAST(DATE_FORMAT(MAX(match_date), '%Y%m%d') AS UNSIGNED), 20260524 FROM fact_matches
UNION ALL SELECT '[7] matches: total goals', SUM(home_goals + away_goals), 5561 FROM fact_matches
UNION ALL SELECT '[7] matches: J Gillett', COUNT(*), 85 FROM fact_matches m
       JOIN dim_referee r ON r.referee_id = m.referee_id WHERE r.referee_name = 'J Gillett'
UNION ALL SELECT '[7] view: DISTINCT match_id', COUNT(DISTINCT match_id), 1900 FROM v_team_match
-- points and goals (view points differ from official points for Everton and Nottingham because of the deductions)
UNION ALL SELECT '[7] view points <> official points (2 teams, 2023-24)',
       (SELECT COUNT(*) FROM (SELECT v.team_id FROM v_team_match v
               JOIN fact_standings st ON st.team_id = v.team_id AND st.season_id = v.season_id
               GROUP BY v.team_id, v.season_id, st.points HAVING SUM(v.points) <> st.points) x), 2
UNION ALL SELECT '[7] those 2 teams are Everton and Nottingham',
       (SELECT COUNT(*) FROM (SELECT v.team_id FROM v_team_match v
               JOIN fact_standings st ON st.team_id = v.team_id AND st.season_id = v.season_id
               GROUP BY v.team_id, v.season_id, st.points HAVING SUM(v.points) <> st.points) x
        JOIN dim_team t ON t.team_id = x.team_id WHERE t.team_name IN ('Everton', 'Nottingham')), 2
UNION ALL SELECT '[7] view goals_for <> standings goals_for',
       (SELECT COUNT(*) FROM (SELECT v.team_id FROM v_team_match v
               JOIN fact_standings st ON st.team_id = v.team_id AND st.season_id = v.season_id
               GROUP BY v.team_id, v.season_id, st.goals_for HAVING SUM(v.goals_for) <> st.goals_for) x), 0
UNION ALL SELECT '[7] home + away points <> standings points (same 2 teams)',
       (SELECT COUNT(*) FROM (SELECT st.team_id FROM fact_standings st
               JOIN fact_team_home_away h ON h.team_id = st.team_id AND h.season_id = st.season_id
               GROUP BY st.team_id, st.season_id, st.points HAVING SUM(h.points) <> st.points) x), 2
UNION ALL SELECT '[7] opponent goals + own goals = goals_against',
       (SELECT COUNT(*) FROM fact_team_season_stats o
               JOIN fact_team_season_stats t ON t.team_id = o.team_id AND t.season_id = o.season_id AND t.perspective = 'Team'
               JOIN fact_standings st ON st.team_id = o.team_id AND st.season_id = o.season_id
        WHERE o.perspective = 'Opponent' AND o.goals + t.own_goals = st.goals_against), 100
-- scorers and players
UNION ALL SELECT '[7] standings: scorer split rows', COUNT(*), 100 FROM fact_standings
       WHERE scorer_name IS NOT NULL AND scorer_goals IS NOT NULL
UNION ALL SELECT '[7] standings: rows with tied scorers', COUNT(*), 12 FROM fact_standings WHERE scorer_name LIKE '%,%'
UNION ALL SELECT '[7] players: player-seasons with 2 teams',
       (SELECT COUNT(*) FROM (SELECT 1 FROM fact_player_season GROUP BY player_id, season_id HAVING COUNT(*) > 1) x), 60
UNION ALL SELECT '[7] players: nation values that contain a space', COUNT(*), 0 FROM dim_player WHERE nation LIKE '% %'
UNION ALL SELECT '[7] players: ENG players', COUNT(*), 378 FROM dim_player WHERE nation = 'ENG'
UNION ALL SELECT '[7] players: Born NULL', COUNT(*), 1 FROM dim_player WHERE born IS NULL
UNION ALL SELECT '[7] names with extra spaces',
       (SELECT COUNT(*) FROM dim_team WHERE team_name <> TRIM(team_name))
     + (SELECT COUNT(*) FROM dim_player WHERE player_name <> TRIM(player_name))
     + (SELECT COUNT(*) FROM dim_referee WHERE referee_name <> TRIM(referee_name)), 0
-- No-truncation checks: column sum in stg must equal the sum in the fact.
-- (stg is dropped in section 8, so these checks must stay here)
UNION ALL SELECT '[7] no truncation: players nineties',
       (SELECT SUM(nineties) FROM fact_player_season), (SELECT SUM(Playing_Time_90s) FROM stg_players_stats)
UNION ALL SELECT '[7] no truncation: keepers nineties',
       (SELECT SUM(nineties) FROM fact_player_goalkeeping), (SELECT SUM(Playing_Time_90s) FROM stg_keepers_stats)
UNION ALL SELECT '[7] no truncation: keepers save_pct',
       (SELECT SUM(save_pct) FROM fact_player_goalkeeping), (SELECT SUM(Performance_Save_Pct) FROM stg_keepers_stats)
UNION ALL SELECT '[7] no truncation: keepers clean_sheet_pct',
       (SELECT SUM(clean_sheet_pct) FROM fact_player_goalkeeping), (SELECT SUM(Performance_CS_Pct) FROM stg_keepers_stats)
UNION ALL SELECT '[7] no truncation: keepers pk_save_pct',
       (SELECT SUM(pk_save_pct) FROM fact_player_goalkeeping), (SELECT SUM(Penalty_Kicks_Save_Pct) FROM stg_keepers_stats)
UNION ALL SELECT '[7] no truncation: team nineties',
       (SELECT SUM(nineties) FROM fact_team_season_stats WHERE perspective = 'Team'), (SELECT SUM(Playing_Time_90s) FROM stg_squad_stats)
UNION ALL SELECT '[7] no truncation: team avg_age',
       (SELECT SUM(avg_age) FROM fact_team_season_stats WHERE perspective = 'Team'), (SELECT SUM(Age) FROM stg_squad_stats)
UNION ALL SELECT '[7] no truncation: team gk save_pct',
       (SELECT SUM(save_pct) FROM fact_team_goalkeeping WHERE perspective = 'Team'), (SELECT SUM(Performance_Save_Pct) FROM stg_squad_goalkeeping)
UNION ALL SELECT '[7] no truncation: team gk clean_sheet_pct',
       (SELECT SUM(clean_sheet_pct) FROM fact_team_goalkeeping WHERE perspective = 'Team'), (SELECT SUM(Performance_CS_Pct) FROM stg_squad_goalkeeping);

-- ---------------------------------------------------------------------
--  8) Drop staging tables (so they do not show in the ERD) + final check result
--     All checks that need stg_* are done above. No FK points to them, so dropping is safe.
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS stg_matches, stg_rank_overall, stg_rank_home_away, stg_squad_stats, stg_squad_shooting,
                     stg_squad_goalkeeping, stg_squad_misc, stg_squad_playingtime, stg_opponent_stats,
                     stg_opponent_shooting, stg_opponent_goalkeeping, stg_opponent_misc, stg_opponent_playingtime,
                     stg_players_stats, stg_players_shooting, stg_keepers_stats;

INSERT INTO tmp_checks (check_name, actual, expected)
SELECT '[8] stg tables left in database', COUNT(*), 0
FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name LIKE 'stg\_%'
UNION ALL
SELECT '[8] base tables (5 dim + 7 fact)', COUNT(*), 12
FROM information_schema.tables WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE';

-- Full result (every row must be PASS)
SELECT check_name, actual, expected, IF(actual <=> expected, 'PASS', 'FAIL') AS status
FROM tmp_checks ORDER BY id;

SELECT COUNT(*) AS total_checks, SUM(actual <=> expected) AS passed, SUM(NOT (actual <=> expected)) AS failed
FROM tmp_checks;

-- =====================================================================
--  9) Analysis questions (IDs in the names = IDs from PL_Research_Questions_v2.xlsx)
--  Rules used in every question:
--    * Rank and official points come from fact_standings. v_team_match is for match-level analysis only.
--    * fact_team_season_stats and fact_team_goalkeeping have perspective: always set it ('Team' or 'Opponent').
--    * Players: goalkeepers (position = 'GK') are excluded from attacking analysis.
--    * r = Pearson only (describes the relationship). No p-value or regression: those are in Python.
--    * Each sample is 100 team-seasons and teams repeat, so r is an indicator, not proof of causation.
-- =====================================================================

-- ---------------------------------------------------------------------
--  Quick checks before the analysis
-- ---------------------------------------------------------------------
-- Position values (expected: GK, DF, MF, FW and combinations)
SELECT position, COUNT(*) AS player_seasons FROM fact_player_season GROUP BY position ORDER BY player_seasons DESC;

-- Is possession available in every season? (TQ2)
SELECT s.season_label, COUNT(*) AS team_rows, COUNT(tm.possession) AS with_possession
FROM fact_team_season_stats tm JOIN dim_season s ON s.season_id = tm.season_id
WHERE tm.perspective = 'Team' GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- =====================================================================
--  A) League evolution
-- =====================================================================
-- LQ1: average goals per match in each season
SELECT s.season_label, COUNT(*) AS matches, SUM(m.home_goals + m.away_goals) AS goals,
       ROUND(1.0 * SUM(m.home_goals + m.away_goals) / COUNT(*), 2) AS goals_per_match
FROM fact_matches m JOIN dim_season s ON s.season_id = m.season_id
GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- LQ2 / IQ5: competitive balance (official points). "Big teams" = top 4 in the table.
SELECT s.season_label,
       ROUND(STDDEV_POP(f.points), 2) AS std_points,
       MAX(f.points) - MIN(f.points) AS points_range,
       ROUND(AVG(CASE WHEN f.league_rank <= 4 THEN f.points END), 1) AS top4_avg_points,
       ROUND(AVG(CASE WHEN f.league_rank > 4 THEN f.points END), 1) AS rest_avg_points,
       ROUND(AVG(CASE WHEN f.league_rank <= 4 THEN f.points END) - AVG(CASE WHEN f.league_rank > 4 THEN f.points END), 1) AS gap
FROM fact_standings f JOIN dim_season s ON s.season_id = f.season_id
GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- LQ3 / SQ1 (descriptive part): home advantage per season. Chi-square test is in Python.
SELECT s.season_label, COUNT(*) AS matches,
       ROUND(100.0 * SUM(CASE WHEN m.result = 'H' THEN 1 ELSE 0 END) / COUNT(*), 1) AS home_win_pct,
       ROUND(100.0 * SUM(CASE WHEN m.result = 'D' THEN 1 ELSE 0 END) / COUNT(*), 1) AS draw_pct,
       ROUND(100.0 * SUM(CASE WHEN m.result = 'A' THEN 1 ELSE 0 END) / COUNT(*), 1) AS away_win_pct,
       ROUND(AVG(m.home_goals), 2) AS avg_home_goals, ROUND(AVG(m.away_goals), 2) AS avg_away_goals,
       ROUND(AVG(m.home_goals) - AVG(m.away_goals), 2) AS home_goal_edge
FROM fact_matches m JOIN dim_season s ON s.season_id = m.season_id
GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- LQ4: promoted teams = team in a season that was not in the previous season. "Succeeded" = appears in the next season.
-- Limits: no 2020/21 data, so 2021/22 promoted teams are unknown. The last season's outcome is still unknown.
WITH promoted AS (
    SELECT cur.team_id, cur.season_id,
           CASE WHEN nxt.team_id IS NOT NULL THEN 'stayed'
                WHEN cur.season_id = (SELECT MAX(season_id) FROM dim_season) THEN 'unknown'
                ELSE 'relegated' END AS outcome
    FROM fact_standings cur
    LEFT JOIN fact_standings prv ON prv.team_id = cur.team_id AND prv.season_id = cur.season_id - 1
    LEFT JOIN fact_standings nxt ON nxt.team_id = cur.team_id AND nxt.season_id = cur.season_id + 1
    WHERE cur.season_id > (SELECT MIN(season_id) FROM dim_season) AND prv.team_id IS NULL
)
SELECT s.season_label AS promoted_in, COUNT(*) AS promoted_teams,
       SUM(CASE WHEN p.outcome = 'stayed' THEN 1 ELSE 0 END) AS stayed_next_season,
       SUM(CASE WHEN p.outcome = 'relegated' THEN 1 ELSE 0 END) AS relegated_after_one_season,
       SUM(CASE WHEN p.outcome = 'unknown' THEN 1 ELSE 0 END) AS unknown
FROM promoted p JOIN dim_season s ON s.season_id = p.season_id
GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- IQ8: goal timing (first half vs second half). No goal minute in the data, only two halves.
SELECT s.season_label,
       SUM(m.ht_home_goals + m.ht_away_goals) AS first_half_goals,
       SUM(m.home_goals + m.away_goals - m.ht_home_goals - m.ht_away_goals) AS second_half_goals,
       ROUND(100.0 * SUM(m.ht_home_goals + m.ht_away_goals) / SUM(m.home_goals + m.away_goals), 1) AS first_half_pct,
       ROUND(100.0 * SUM(m.home_goals + m.away_goals - m.ht_home_goals - m.ht_away_goals) / SUM(m.home_goals + m.away_goals), 1) AS second_half_pct
FROM fact_matches m JOIN dim_season s ON s.season_id = m.season_id
GROUP BY s.season_id, s.season_label ORDER BY s.season_id;

-- XQ2 / SQ3 (descriptive part): half-time result vs full-time result
SELECT m.ht_result, m.result AS full_time_result, COUNT(*) AS matches,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY m.ht_result), 1) AS pct_of_ht_result
FROM fact_matches m GROUP BY m.ht_result, m.result ORDER BY m.ht_result, m.result;

SELECT COUNT(*) AS matches, SUM(CASE WHEN ht_result <> result THEN 1 ELSE 0 END) AS result_changed,
       ROUND(100.0 * SUM(CASE WHEN ht_result <> result THEN 1 ELSE 0 END) / COUNT(*), 1) AS changed_pct
FROM fact_matches;

-- =====================================================================
--  B) Team performance (attack and defence)
-- =====================================================================
-- TQ1 / TQ2 / TQ3 / TQ4 / DQ2 / DQ4 / XQ5: Pearson r between team-season measures
-- DQ2 note: opponent goals + own goals = GA was verified. Shots are assumed to have the same meaning.
WITH b AS (
    SELECT st.league_rank, st.points, st.goals_for, st.goals_against, st.goal_diff,
           tm.possession, tm.shots, 1.0 * tm.goals / NULLIF(tm.shots, 0) AS goals_per_shot,
           op.shots AS opp_shots, op.shots_on_target AS opp_sot, gk.clean_sheets
    FROM fact_standings st
    JOIN fact_team_season_stats tm ON tm.team_id = st.team_id AND tm.season_id = st.season_id AND tm.perspective = 'Team'
    JOIN fact_team_season_stats op ON op.team_id = st.team_id AND op.season_id = st.season_id AND op.perspective = 'Opponent'
    JOIN fact_team_goalkeeping gk ON gk.team_id = st.team_id AND gk.season_id = st.season_id AND gk.perspective = 'Team'
), pairs AS (
    SELECT 'TQ1 goals_for vs league_rank (expect negative)' AS pair, goals_for AS x, league_rank AS y FROM b
    UNION ALL SELECT 'TQ1 goals_for vs points', goals_for, points FROM b
    UNION ALL SELECT 'TQ2 possession vs points', possession, points FROM b
    UNION ALL SELECT 'TQ3 shots vs goals_per_shot', shots, goals_per_shot FROM b
    UNION ALL SELECT 'TQ3 shots vs goals_for', shots, goals_for FROM b
    UNION ALL SELECT 'TQ4/DQ4 goals_against vs points', goals_against, points FROM b
    UNION ALL SELECT 'TQ4 clean_sheets vs points', clean_sheets, points FROM b
    UNION ALL SELECT 'DQ2 opponent shots vs goals_against', opp_shots, goals_against FROM b
    UNION ALL SELECT 'DQ2 opponent shots_on_target vs goals_against', opp_sot, goals_against FROM b
    UNION ALL SELECT 'XQ5 goal_diff vs points', goal_diff, points FROM b
)
SELECT pair, COUNT(*) AS n,
       ROUND((AVG(x * y) - AVG(x) * AVG(y)) / (STDDEV_POP(x) * STDDEV_POP(y)), 3) AS r
FROM pairs GROUP BY pair ORDER BY pair;

-- IQ2 / IQ3: consistency across two consecutive seasons (team rank, and goals-per-shot efficiency)
-- IQ2: correlation of ranks = Spearman. Only 4 season pairs, and relegated teams drop out.
WITH cur AS (
    SELECT st.team_id, st.season_id, st.league_rank, 1.0 * tm.goals / NULLIF(tm.shots, 0) AS gps
    FROM fact_standings st
    JOIN fact_team_season_stats tm ON tm.team_id = st.team_id AND tm.season_id = st.season_id AND tm.perspective = 'Team'
), pairs AS (
    SELECT 'IQ2 league_rank: this vs next season' AS pair, a.league_rank AS x, nx.league_rank AS y
    FROM cur a JOIN cur nx ON nx.team_id = a.team_id AND nx.season_id = a.season_id + 1
    UNION ALL
    SELECT 'IQ3 goals_per_shot: this vs next season', a.gps, nx.gps
    FROM cur a JOIN cur nx ON nx.team_id = a.team_id AND nx.season_id = a.season_id + 1
)
SELECT pair, COUNT(*) AS n,
       ROUND((AVG(x * y) - AVG(x) * AVG(y)) / (STDDEV_POP(x) * STDDEV_POP(y)), 3) AS r
FROM pairs GROUP BY pair ORDER BY pair;

-- AQ1: most efficient teams at turning shots into goals (all seasons, min 3 seasons)
SELECT t.team_name, COUNT(*) AS seasons, SUM(tm.shots) AS shots, SUM(tm.shots_on_target) AS shots_on_target,
       SUM(tm.goals) AS goals,
       ROUND(1.0 * SUM(tm.goals) / SUM(tm.shots), 3) AS goals_per_shot,
       ROUND(1.0 * SUM(tm.goals) / SUM(tm.shots_on_target), 3) AS goals_per_shot_on_target
FROM fact_team_season_stats tm JOIN dim_team t ON t.team_id = tm.team_id
WHERE tm.perspective = 'Team'
GROUP BY t.team_id, t.team_name HAVING COUNT(*) >= 3
ORDER BY goals_per_shot DESC;

-- AQ3: teams that depend on one top scorer. First, the gap between team goals and player goals.
-- Expected gap is close to total own_goals (own goals count for the team, not for a player). If much bigger, check the data.
SELECT (SELECT SUM(goals_for) FROM fact_standings) AS team_goals_official,
       (SELECT SUM(goals) FROM fact_player_season) AS player_goals_sum,
       (SELECT SUM(goals_for) FROM fact_standings) - (SELECT SUM(goals) FROM fact_player_season) AS gap,
       (SELECT SUM(own_goals) FROM fact_team_season_stats WHERE perspective = 'Team') AS team_own_goals;

-- Top scorer's goals as % of official team goals (min 3 seasons)
WITH top_scorer AS (
    SELECT team_id, season_id, MAX(goals) AS top_goals FROM fact_player_season GROUP BY team_id, season_id
)
SELECT t.team_name, COUNT(*) AS seasons,
       ROUND(100.0 * AVG(1.0 * ts.top_goals / st.goals_for), 1) AS avg_top_scorer_share_pct,
       ROUND(100.0 * MAX(1.0 * ts.top_goals / st.goals_for), 1) AS max_top_scorer_share_pct
FROM fact_standings st
JOIN top_scorer ts ON ts.team_id = st.team_id AND ts.season_id = st.season_id
JOIN dim_team t ON t.team_id = st.team_id
GROUP BY t.team_id, t.team_name HAVING COUNT(*) >= 3
ORDER BY avg_top_scorer_share_pct DESC;

-- DQ1: best defensive teams across seasons (min 3 seasons)
SELECT t.team_name, COUNT(*) AS seasons, SUM(st.goals_against) AS goals_against,
       ROUND(1.0 * SUM(st.goals_against) / SUM(st.matches_played), 2) AS ga_per_match,
       SUM(gk.clean_sheets) AS clean_sheets,
       ROUND(100.0 * SUM(gk.clean_sheets) / SUM(st.matches_played), 1) AS clean_sheet_pct
FROM fact_standings st
JOIN fact_team_goalkeeping gk ON gk.team_id = st.team_id AND gk.season_id = st.season_id AND gk.perspective = 'Team'
JOIN dim_team t ON t.team_id = st.team_id
GROUP BY t.team_id, t.team_name HAVING COUNT(*) >= 3
ORDER BY ga_per_match;

-- IQ1: form. Points per match in the first 19 matches vs the last 19
-- (from the view, so Everton and Nottingham points are before the deduction).
WITH ordered AS (
    SELECT v.team_id, v.season_id, v.points,
           ROW_NUMBER() OVER (PARTITION BY v.team_id, v.season_id ORDER BY v.match_date, v.match_id) AS rn
    FROM v_team_match v
)
SELECT t.team_name, COUNT(DISTINCT o.season_id) AS seasons,
       ROUND(AVG(CASE WHEN o.rn <= 19 THEN o.points END), 2) AS points_per_match_first_19,
       ROUND(AVG(CASE WHEN o.rn > 19 THEN o.points END), 2) AS points_per_match_last_19,
       ROUND(AVG(CASE WHEN o.rn > 19 THEN o.points END) - AVG(CASE WHEN o.rn <= 19 THEN o.points END), 2) AS ppm_change
FROM ordered o JOIN dim_team t ON t.team_id = o.team_id
GROUP BY t.team_id, t.team_name ORDER BY ppm_change DESC;

-- IQ4: matches where the team had more shots but did not win
-- (view grain is team x match, so COUNT(*) is correct here).
-- Playing style matters (counter-attacking teams), so this is a description, not a judgement.
-- Shows teams with at least 30 matches of having more shots.
SELECT team_name, matches, more_shots_matches, more_shots_no_win,
       ROUND(100.0 * more_shots_no_win / more_shots_matches, 1) AS no_win_pct
FROM (
    SELECT t.team_name, COUNT(*) AS matches,
           SUM(CASE WHEN v.shots_for > v.shots_against THEN 1 ELSE 0 END) AS more_shots_matches,
           SUM(CASE WHEN v.shots_for > v.shots_against AND v.result <> 'W' THEN 1 ELSE 0 END) AS more_shots_no_win
    FROM v_team_match v JOIN dim_team t ON t.team_id = v.team_id
    GROUP BY t.team_id, t.team_name
) x
WHERE more_shots_matches >= 30
ORDER BY no_win_pct DESC;

-- =====================================================================
--  C) Players (goalkeepers excluded)
-- =====================================================================
-- AQ2 / PQ1: most productive players (goals + assists, all seasons)
WITH p AS (
    SELECT player_id, SUM(goals) AS goals, SUM(assists) AS assists, SUM(minutes) AS minutes
    FROM fact_player_season WHERE COALESCE(position, '') <> 'GK' GROUP BY player_id
)
SELECT d.player_name, d.born, p.goals, p.assists, p.goals + p.assists AS goals_plus_assists, p.minutes
FROM p JOIN dim_player d ON d.player_id = p.player_id
ORDER BY goals_plus_assists DESC, p.minutes ASC LIMIT 15;

-- PQ2: most efficient players per minute (goals + assists per 90, min 900 total minutes)
WITH p AS (
    SELECT player_id, SUM(goals) AS goals, SUM(assists) AS assists, SUM(minutes) AS minutes
    FROM fact_player_season WHERE COALESCE(position, '') <> 'GK' GROUP BY player_id
)
SELECT d.player_name, d.born, p.minutes, p.goals, p.assists,
       ROUND(90.0 * p.goals / p.minutes, 2) AS goals_per90,
       ROUND(90.0 * (p.goals + p.assists) / p.minutes, 2) AS goals_plus_assists_per90
FROM p JOIN dim_player d ON d.player_id = p.player_id
WHERE p.minutes >= 900
ORDER BY goals_plus_assists_per90 DESC LIMIT 15;

-- PQ3: minutes played vs output (player x season). Correlation with raw minutes is almost obvious, so we add a per-90 version.
WITH ps AS (
    SELECT player_id, season_id, SUM(minutes) AS minutes, SUM(goals + assists) AS ga
    FROM fact_player_season WHERE COALESCE(position, '') <> 'GK' GROUP BY player_id, season_id
), pairs AS (
    SELECT 'PQ3 minutes vs goals+assists (all player-seasons)' AS pair, minutes AS x, ga AS y FROM ps
    UNION ALL
    SELECT 'PQ3 minutes vs goals+assists per90 (900+ minutes)', minutes, 90.0 * ga / minutes FROM ps WHERE minutes >= 900
)
SELECT pair, COUNT(*) AS n,
       ROUND((AVG(x * y) - AVG(x) * AVG(y)) / (STDDEV_POP(x) * STDDEV_POP(y)), 3) AS r
FROM pairs GROUP BY pair ORDER BY pair;

-- PQ4 / IQ7 (descriptive part): age vs playing time and output.
-- Compares different players at different ages (does not follow one player over time).
-- Quadratic curve is in Python. Output per 90 uses player-seasons with 900+ minutes.
SELECT CASE WHEN age <= 20 THEN '20 or less' WHEN age <= 23 THEN '21-23' WHEN age <= 26 THEN '24-26'
            WHEN age <= 29 THEN '27-29' WHEN age <= 32 THEN '30-32' ELSE '33+' END AS age_group,
       COUNT(*) AS player_seasons, ROUND(AVG(minutes), 0) AS avg_minutes, ROUND(AVG(starts), 1) AS avg_starts,
       SUM(CASE WHEN minutes >= 900 THEN 1 ELSE 0 END) AS seasons_900plus,
       ROUND(90.0 * SUM(CASE WHEN minutes >= 900 THEN goals + assists END)
                  / SUM(CASE WHEN minutes >= 900 THEN minutes END), 2) AS goals_plus_assists_per90_900plus
FROM fact_player_season
WHERE age IS NOT NULL AND COALESCE(position, '') <> 'GK'
GROUP BY age_group ORDER BY MIN(age);

-- PQ5: most consistent players (900+ minutes in at least 4 seasons, average output of 0.25 per 90 or more)
-- cv = standard deviation / mean. Lower cv = more stable output across seasons. A player = name + birth year.
WITH ps AS (
    SELECT player_id, season_id, 90.0 * SUM(goals + assists) / SUM(minutes) AS ga90
    FROM fact_player_season WHERE COALESCE(position, '') <> 'GK'
    GROUP BY player_id, season_id HAVING SUM(minutes) >= 900
)
SELECT d.player_name, d.born, COUNT(*) AS seasons_900plus,
       ROUND(AVG(ps.ga90), 2) AS avg_ga_per90, ROUND(STDDEV_POP(ps.ga90), 2) AS std_ga_per90,
       ROUND(STDDEV_POP(ps.ga90) / AVG(ps.ga90), 2) AS cv
FROM ps JOIN dim_player d ON d.player_id = ps.player_id
GROUP BY ps.player_id, d.player_name, d.born
HAVING COUNT(*) >= 4 AND AVG(ps.ga90) >= 0.25
ORDER BY cv ASC LIMIT 20;

-- DQ3: best goalkeepers (min 1800 total minutes). save% is calculated as saves / shots_on_target_against.
WITH g AS (
    SELECT player_id, COUNT(*) AS seasons, SUM(minutes) AS minutes, SUM(shots_on_target_against) AS sota,
           SUM(saves) AS saves, SUM(goals_against) AS goals_against, SUM(clean_sheets) AS clean_sheets
    FROM fact_player_goalkeeping GROUP BY player_id
)
SELECT d.player_name, g.seasons, g.minutes, g.sota, g.saves,
       ROUND(100.0 * g.saves / g.sota, 1) AS save_pct,
       ROUND(90.0 * g.goals_against / g.minutes, 2) AS goals_against_per90,
       ROUND(90.0 * g.clean_sheets / g.minutes, 2) AS clean_sheets_per90
FROM g JOIN dim_player d ON d.player_id = g.player_id
WHERE g.minutes >= 1800
ORDER BY save_pct DESC LIMIT 15;

-- XQ4: effect of penalties on top scorers (top 15). Numbers are small, so be careful with conclusions.
WITH p AS (
    SELECT player_id, SUM(goals) AS goals, SUM(non_pen_goals) AS non_pen_goals,
           SUM(pens_scored) AS pens_scored, SUM(pens_attempted) AS pens_attempted
    FROM fact_player_season GROUP BY player_id
)
SELECT d.player_name, d.born, p.goals, p.non_pen_goals, p.pens_scored, p.pens_attempted,
       ROUND(100.0 * p.pens_scored / p.goals, 1) AS pens_share_of_goals_pct
FROM p JOIN dim_player d ON d.player_id = p.player_id
ORDER BY p.goals DESC LIMIT 15;

-- =====================================================================
--  D) Referees
-- =====================================================================
-- XQ1 / SQ7 (descriptive part): do referees differ in fouls and cards? (min 30 matches)
-- Referees are not assigned randomly, so we say "difference", not "bias". Kruskal-Wallis is in Python.
SELECT r.referee_name, COUNT(*) AS matches,
       ROUND(AVG(m.home_fouls + m.away_fouls), 1) AS fouls_per_match,
       ROUND(AVG(m.home_yellow + m.away_yellow), 2) AS yellows_per_match,
       ROUND(AVG(m.home_red + m.away_red), 3) AS reds_per_match
FROM fact_matches m JOIN dim_referee r ON r.referee_id = m.referee_id
GROUP BY r.referee_id, r.referee_name HAVING COUNT(*) >= 30
ORDER BY yellows_per_match DESC;
