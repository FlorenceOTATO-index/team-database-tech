-- FARS: one-time Workbench setup for a 31-table analysis workspace.
-- Author: Tzu-Yang Huang (Matt).
-- Run in Workbench, then use fars_analysis_31 as the default schema.
-- Expand its Views node: each view reads the corresponding existing fars table.
-- No source data is copied, updated or dropped; no account/grant is changed.
-- CREATE VIEW deliberately has no OR REPLACE: existing objects are not overwritten.
-- Run this setup once; later just select fars_analysis_31 in Workbench.
-- This is a convenience workspace, not an access-control boundary.
-- Explicit USE fars or fars.some_table still uses the original database.
-- New analysis SQL should keep the selected schema and use unqualified core names.
-- If your source database has another name, replace `fars`. below before setup.
-- Source core list: docs/schema/core-schema.md at main d880bddd.

CREATE DATABASE IF NOT EXISTS `fars_analysis_31`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`acc_aux`
AS SELECT * FROM `fars`.`acc_aux`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`accident`
AS SELECT * FROM `fars`.`accident`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`calendar`
AS SELECT * FROM `fars`.`calendar`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`cevent`
AS SELECT * FROM `fars`.`cevent`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`code_labels`
AS SELECT * FROM `fars`.`code_labels`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`crash_unit`
AS SELECT * FROM `fars`.`crash_unit`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`crashrf`
AS SELECT * FROM `fars`.`crashrf`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`damage`
AS SELECT * FROM `fars`.`damage`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`distract`
AS SELECT * FROM `fars`.`distract`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`drimpair`
AS SELECT * FROM `fars`.`drimpair`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`driverrf`
AS SELECT * FROM `fars`.`driverrf`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`drugs`
AS SELECT * FROM `fars`.`drugs`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`factor`
AS SELECT * FROM `fars`.`factor`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`maneuver`
AS SELECT * FROM `fars`.`maneuver`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`miacc`
AS SELECT * FROM `fars`.`miacc`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`midrvacc`
AS SELECT * FROM `fars`.`midrvacc`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`miper`
AS SELECT * FROM `fars`.`miper`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`parkwork`
AS SELECT * FROM `fars`.`parkwork`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`pbtype`
AS SELECT * FROM `fars`.`pbtype`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`per_aux`
AS SELECT * FROM `fars`.`per_aux`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`person`
AS SELECT * FROM `fars`.`person`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`personrf`
AS SELECT * FROM `fars`.`personrf`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`race`
AS SELECT * FROM `fars`.`race`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`safetyeq`
AS SELECT * FROM `fars`.`safetyeq`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`veh_aux`
AS SELECT * FROM `fars`.`veh_aux`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`vehicle`
AS SELECT * FROM `fars`.`vehicle`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`vehiclesf`
AS SELECT * FROM `fars`.`vehiclesf`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`vevent`
AS SELECT * FROM `fars`.`vevent`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`violatn`
AS SELECT * FROM `fars`.`violatn`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`vision`
AS SELECT * FROM `fars`.`vision`;

CREATE SQL SECURITY INVOKER VIEW `fars_analysis_31`.`weather`
AS SELECT * FROM `fars`.`weather`;

USE `fars_analysis_31`;
SHOW FULL TABLES FROM `fars_analysis_31`;
