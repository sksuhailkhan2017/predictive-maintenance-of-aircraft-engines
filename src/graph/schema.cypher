CREATE CONSTRAINT report_id_unique IF NOT EXISTS
FOR (n:Report) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT section_name_unique IF NOT EXISTS
FOR (n:Section) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT part_name_unique IF NOT EXISTS
FOR (n:Part) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT condition_name_unique IF NOT EXISTS
FOR (n:Condition) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT nature_code_unique IF NOT EXISTS
FOR (n:Nature) REQUIRE n.code IS UNIQUE;

CREATE CONSTRAINT action_code_unique IF NOT EXISTS
FOR (n:Action) REQUIRE n.code IS UNIQUE;

CREATE CONSTRAINT engine_model_name_unique IF NOT EXISTS
FOR (n:EngineModel) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT nasa_subset_name_unique IF NOT EXISTS
FOR (n:NasaSubset) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT sensor_name_unique IF NOT EXISTS
FOR (n:Sensor) REQUIRE n.name IS UNIQUE;