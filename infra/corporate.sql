BEGIN;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA infra_archive;
CREATE ROLE infra_workspace NOLOGIN;
REVOKE ALL ON SCHEMA infra_archive FROM PUBLIC;
GRANT USAGE ON SCHEMA infra_archive TO infra_workspace;

CREATE TABLE infra_archive.projects (
    id uuid PRIMARY KEY,
    organization text NOT NULL,
    name text NOT NULL
);
CREATE TABLE infra_archive.memberships (
    project uuid NOT NULL REFERENCES infra_archive.projects,
    member name NOT NULL,
    role text NOT NULL CHECK (role IN ('reader','editor','reviewer','approver')),
    PRIMARY KEY(project,member)
);
CREATE TABLE infra_archive.revisions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    project uuid NOT NULL REFERENCES infra_archive.projects,
    author name NOT NULL DEFAULT SESSION_USER,
    uploaded_at timestamptz NOT NULL DEFAULT now(),
    package bytea NOT NULL,
    sha text NOT NULL CHECK (sha ~ '^[0-9a-f]{64}$'),
    UNIQUE(project,id)
);
CREATE TABLE infra_archive.features (
    project uuid NOT NULL,
    revision bigint NOT NULL,
    ordinal integer NOT NULL CHECK (ordinal>0),
    shape public.geometry(Geometry,4326) NOT NULL,
    PRIMARY KEY(project,revision,ordinal),
    FOREIGN KEY(project,revision) REFERENCES infra_archive.revisions(project,id)
);
CREATE INDEX archive_shapes ON infra_archive.features USING gist(shape);
CREATE TABLE infra_archive.decisions (
    project uuid NOT NULL,
    revision bigint NOT NULL,
    stage text NOT NULL CHECK (stage IN ('reviewer','approver')),
    author name NOT NULL DEFAULT SESSION_USER,
    evidence text NOT NULL CHECK (length(trim(evidence)) BETWEEN 1 AND 200),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(revision,stage),
    FOREIGN KEY(project,revision) REFERENCES infra_archive.revisions(project,id)
);
CREATE TABLE infra_archive.events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    project uuid NOT NULL REFERENCES infra_archive.projects,
    revision bigint NOT NULL,
    actor name NOT NULL,
    event text NOT NULL,
    at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE infra_archive.memberships ENABLE ROW LEVEL SECURITY;
CREATE POLICY membership_self ON infra_archive.memberships FOR SELECT
    USING (member=SESSION_USER);
ALTER TABLE infra_archive.projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY project_read ON infra_archive.projects FOR SELECT
    USING (EXISTS (SELECT 1 FROM infra_archive.memberships m WHERE m.project=projects.id));
ALTER TABLE infra_archive.revisions ENABLE ROW LEVEL SECURITY;
CREATE POLICY revision_read ON infra_archive.revisions FOR SELECT
    USING (EXISTS (SELECT 1 FROM infra_archive.memberships m WHERE m.project=revisions.project));
CREATE POLICY revision_write ON infra_archive.revisions FOR INSERT
    WITH CHECK (author=SESSION_USER AND EXISTS
        (SELECT 1 FROM infra_archive.memberships m WHERE m.project=revisions.project AND m.role='editor'));
ALTER TABLE infra_archive.features ENABLE ROW LEVEL SECURITY;
CREATE POLICY feature_read ON infra_archive.features FOR SELECT
    USING (EXISTS (SELECT 1 FROM infra_archive.memberships m WHERE m.project=features.project));
CREATE POLICY feature_write ON infra_archive.features FOR INSERT
    WITH CHECK (EXISTS (SELECT 1 FROM infra_archive.revisions r
        JOIN infra_archive.memberships m ON m.project=r.project
        WHERE r.id=features.revision AND r.project=features.project AND r.author=SESSION_USER AND m.role='editor'));
ALTER TABLE infra_archive.decisions ENABLE ROW LEVEL SECURITY;
CREATE POLICY decision_read ON infra_archive.decisions FOR SELECT
    USING (EXISTS (SELECT 1 FROM infra_archive.memberships m WHERE m.project=decisions.project));
CREATE POLICY decision_write ON infra_archive.decisions FOR INSERT
    WITH CHECK (author=SESSION_USER AND EXISTS
        (SELECT 1 FROM infra_archive.memberships m WHERE m.project=decisions.project AND m.role=decisions.stage));
ALTER TABLE infra_archive.events ENABLE ROW LEVEL SECURITY;
CREATE POLICY event_read ON infra_archive.events FOR SELECT
    USING (EXISTS (SELECT 1 FROM infra_archive.memberships m WHERE m.project=events.project));

CREATE FUNCTION infra_archive.confirm_stage() RETURNS trigger
    LANGUAGE plpgsql SET search_path=pg_catalog,infra_archive AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM revisions r
        WHERE r.project=NEW.project AND r.id=NEW.revision AND r.author<>SESSION_USER) THEN
        RAISE EXCEPTION 'Autor da revisão precisa ser distinto do preparador' USING ERRCODE='23514';
    END IF;
    IF NEW.stage='approver' AND NOT EXISTS (
        SELECT 1 FROM decisions d WHERE d.revision=NEW.revision AND d.stage='reviewer' AND d.author<>SESSION_USER
    ) THEN
        RAISE EXCEPTION 'Aprovação exige revisão anterior e autoria distinta' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER validate_decision BEFORE INSERT ON infra_archive.decisions
    FOR EACH ROW EXECUTE FUNCTION infra_archive.confirm_stage();

CREATE FUNCTION infra_archive.capture_event() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,infra_archive AS $$
BEGIN
    IF TG_TABLE_NAME='revisions' THEN
        INSERT INTO events(project,revision,actor,event) VALUES(NEW.project,NEW.id,SESSION_USER,'Publicação');
    ELSE
        INSERT INTO events(project,revision,actor,event) VALUES(NEW.project,NEW.revision,SESSION_USER,NEW.stage);
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION infra_archive.capture_event() FROM PUBLIC;
CREATE TRIGGER audit_revision AFTER INSERT ON infra_archive.revisions
    FOR EACH ROW EXECUTE FUNCTION infra_archive.capture_event();
CREATE TRIGGER audit_decision AFTER INSERT ON infra_archive.decisions
    FOR EACH ROW EXECUTE FUNCTION infra_archive.capture_event();

GRANT SELECT ON ALL TABLES IN SCHEMA infra_archive TO infra_workspace;
GRANT INSERT(project,package,sha) ON infra_archive.revisions TO infra_workspace;
GRANT INSERT(project,revision,ordinal,shape) ON infra_archive.features TO infra_workspace;
GRANT INSERT(project,revision,stage,evidence) ON infra_archive.decisions TO infra_workspace;
GRANT USAGE ON SEQUENCE infra_archive.revisions_id_seq TO infra_workspace;
COMMIT;
