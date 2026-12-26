-- Optional city and time zone of the devices. "null" means not set.
-- With a city, the server does not look up the location from the IP address of the device.
DELETE FROM `sys_params` WHERE `param_code` IN ('location.city', 'location.timezone');
INSERT INTO `sys_params` (`id`, `param_code`, `param_value`, `value_type`, `param_type`, `remark`) VALUES
(123, 'location.city', 'null', 'string', 1, 'City of the devices, such as Seoul, South Korea. Enter null if you do not want to set it'),
(124, 'location.timezone', 'null', 'string', 1, 'Time zone of the devices, such as Asia/Seoul. Enter null to use the time zone of the server');
