-- Chores, events, and alarms. A reminder belongs to the MAC address of a device and to its user, so it stays when
-- the user gives the device another agent. Points in time are milliseconds since 1970, independent of time zones
CREATE TABLE `ai_reminder` (
    `id` VARCHAR(32) NOT NULL COMMENT 'ID',
    `user_id` BIGINT NOT NULL COMMENT 'Owner',
    `mac_address` VARCHAR(64) NOT NULL COMMENT 'MAC address of the device',
    `kind` VARCHAR(10) NOT NULL COMMENT 'chore, event, or alarm',
    `title` VARCHAR(60) NOT NULL COMMENT 'Title',
    `say` VARCHAR(200) DEFAULT NULL COMMENT 'Own sentence for the announcement',
    `start_date` DATE NOT NULL COMMENT 'First possible date',
    `time` CHAR(5) NOT NULL COMMENT 'Time of the day, HH:mm',
    `time_zone` VARCHAR(64) NOT NULL COMMENT 'Time zone of the date and time',
    `repeat_unit` VARCHAR(10) NOT NULL COMMENT 'none, day, week, month, or year',
    `repeat_interval` INT NOT NULL DEFAULT 1 COMMENT 'Every N units',
    `repeat_days` VARCHAR(20) DEFAULT NULL COMMENT 'Days of the week for the unit week, 0 is Sunday',
    `end_date` DATE DEFAULT NULL COMMENT 'Last possible date',
    `end_count` INT DEFAULT NULL COMMENT 'Ends after this number of dates',
    `early_minutes` VARCHAR(100) DEFAULT NULL COMMENT 'Early reminders in minutes before the time',
    `again_minutes` INT NOT NULL COMMENT 'Minutes between repeated reminders',
    `again_times` INT NOT NULL COMMENT 'Number of repeated reminders, 0 for none',
    `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'Not paused',
    `valid_from` BIGINT NOT NULL COMMENT 'Dates before this time do not count, for example before a change',
    `deleted_at` BIGINT DEFAULT NULL COMMENT 'Deleted rows are kept for one day, for undo',
    `creator` BIGINT DEFAULT NULL COMMENT 'Creator',
    `create_date` DATETIME DEFAULT NULL COMMENT 'Creation time',
    `updater` BIGINT DEFAULT NULL COMMENT 'Updater',
    `update_date` DATETIME DEFAULT NULL COMMENT 'Update time',
    PRIMARY KEY (`id`),
    KEY `idx_user_mac` (`user_id`, `mac_address`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Chores, events, and alarms';

CREATE TABLE `ai_reminder_occurrence` (
    `id` VARCHAR(32) NOT NULL COMMENT 'ID',
    `reminder_id` VARCHAR(32) NOT NULL COMMENT 'ID of the reminder',
    `date` DATE NOT NULL COMMENT 'Date in the time zone of the reminder',
    `planned_at` BIGINT NOT NULL COMMENT 'Planned time',
    `status` VARCHAR(10) NOT NULL COMMENT 'pending, announced, done, skipped, or missed',
    `next_at` BIGINT DEFAULT NULL COMMENT 'Time of the next announcement',
    `announced_times` INT NOT NULL DEFAULT 0 COMMENT 'Announcements so far, without early ones',
    `announced_at` BIGINT DEFAULT NULL COMMENT 'Time of the last announcement',
    `closed_at` BIGINT DEFAULT NULL COMMENT 'When it was done, skipped, or missed',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_reminder_date` (`reminder_id`, `date`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Dates of the reminders';
