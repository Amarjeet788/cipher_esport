-- Create Database if it does not already exist
CREATE DATABASE IF NOT EXISTS cipher_esport;
USE cipher_esport;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_admin TINYINT(1) NOT NULL DEFAULT 0,
    freefire_ign VARCHAR(100) DEFAULT NULL,
    pubg_ign VARCHAR(100) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE users ADD UNIQUE KEY unique_freefire_ign (freefire_ign);
ALTER TABLE users ADD UNIQUE KEY unique_pubg_ign (pubg_ign);

-- Teams Table
CREATE TABLE IF NOT EXISTS teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL,
    captain_id INT NOT NULL,
    game_preference ENUM('PUBG', 'FreeFire') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (captain_id) REFERENCES users(id) ON DELETE CASCADE
);

ALTER TABLE teams ADD UNIQUE KEY unique_team_name (team_name);

-- Team roster and invitation state
CREATE TABLE IF NOT EXISTS team_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    team_id INT NOT NULL,
    user_id INT NOT NULL,
    status ENUM('pending', 'accepted', 'rejected') NOT NULL DEFAULT 'pending',
    invited_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_team_member (team_id, user_id),
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (invited_by) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    notification_type VARCHAR(50) NOT NULL,
    message VARCHAR(255) NOT NULL,
    team_id INT DEFAULT NULL,
    related_user_id INT DEFAULT NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
    ,FOREIGN KEY (related_user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Tournaments Table
CREATE TABLE IF NOT EXISTS tournaments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    game ENUM('PUBG', 'FreeFire') NOT NULL,
    mode ENUM('solo', 'duo', 'squad') NOT NULL DEFAULT 'solo',
    max_teams INT NOT NULL,
    start_date DATETIME NOT NULL,
    status ENUM('Upcoming', 'Ongoing', 'Finished') NOT NULL DEFAULT 'Upcoming',
    bracket_config TEXT DEFAULT NULL
);

-- Tournament Registrations Table
CREATE TABLE IF NOT EXISTS tournament_registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tournament_id INT NOT NULL,
    match_id INT DEFAULT NULL,
    team_id INT DEFAULT NULL,
    player_ign VARCHAR(100) DEFAULT NULL,
    user_id INT NOT NULL,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tournament_id) REFERENCES tournaments(id) ON DELETE CASCADE,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT unique_tournament_team UNIQUE(tournament_id, team_id)
);

-- Matches Table
CREATE TABLE IF NOT EXISTS matches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    game ENUM('PUBG', 'FreeFire') NOT NULL,
    mode ENUM('solo', 'duo', 'squad') NOT NULL,
    max_participants INT NOT NULL,
    start_date DATETIME NOT NULL,
    room_id VARCHAR(100) DEFAULT NULL,
    room_pass VARCHAR(100) DEFAULT NULL,
    status ENUM('Upcoming', 'Ongoing', 'Finished') NOT NULL DEFAULT 'Upcoming',
    is_tournament_round TINYINT(1) NOT NULL DEFAULT 0,
    tournament_id INT DEFAULT NULL,
    tournament_round INT DEFAULT NULL,
    tournament_match_number INT DEFAULT NULL
);

-- Match Registrations Table
CREATE TABLE IF NOT EXISTS match_registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    match_id INT NOT NULL,
    mode ENUM('solo', 'duo', 'squad') NOT NULL,
    team_name VARCHAR(100) DEFAULT NULL,
    player_ign VARCHAR(100) NOT NULL,
    player_slot INT NOT NULL DEFAULT 1,
    user_id INT NOT NULL,
    team_id INT DEFAULT NULL,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ,CONSTRAINT unique_match_user UNIQUE (match_id, user_id)
);

-- Match and tournament result entries
CREATE TABLE IF NOT EXISTS event_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_type ENUM('match', 'tournament') NOT NULL,
    event_id INT NOT NULL,
    rank_position INT NOT NULL,
    participant VARCHAR(150) NOT NULL,
    score VARCHAR(50) DEFAULT NULL,
    notes VARCHAR(255) DEFAULT NULL,
    kills INT DEFAULT NULL,
    placement_points DECIMAL(10, 2) DEFAULT NULL,
    kill_points DECIMAL(10, 2) DEFAULT NULL,
    total_points DECIMAL(10, 2) DEFAULT NULL,
    coin_reward VARCHAR(100) DEFAULT NULL,
    screenshot_url VARCHAR(500) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_event_results (event_type, event_id),
    CONSTRAINT unique_event_placement UNIQUE (event_type, event_id, rank_position),
    CONSTRAINT unique_event_participant UNIQUE (event_type, event_id, participant)
);

-- Support Tickets Table
CREATE TABLE IF NOT EXISTS support_tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    subject VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    status ENUM('Open', 'In Progress', 'Closed') NOT NULL DEFAULT 'Open',
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Support Ticket Replies Table
CREATE TABLE IF NOT EXISTS support_ticket_replies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id INT NOT NULL,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ticket_id) REFERENCES support_tickets(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Redeem vouchers pool for reward redemptions
CREATE TABLE IF NOT EXISTS redeem_vouchers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    label VARCHAR(100) NOT NULL,
    code VARCHAR(100) NOT NULL UNIQUE,
    coins_cost DECIMAL(10, 2) NOT NULL,
    status ENUM('available', 'used') NOT NULL DEFAULT 'available',
    user_id INT DEFAULT NULL,
    redeemed_at TIMESTAMP NULL DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    KEY idx_redeem_status_cost (status, coins_cost),
    CONSTRAINT fk_redeem_voucher_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
