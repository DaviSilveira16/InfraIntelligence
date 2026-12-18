BEGIN IMMEDIATE;
CREATE VIRTUAL TABLE evidence_index USING fts5(
    study UNINDEXED, item UNINDEXED, page UNINDEXED, line UNINDEXED,
    candidate UNINDEXED, excerpt, tokens, tokenize='unicode61 remove_diacritics 2'
);
CREATE VIEW document_lines AS
 SELECT s.id AS study, j.key+1 AS item,
        json_extract(j.value,'$.Página') AS page, json_extract(j.value,'$.Linha') AS line,
        json_extract(j.value,'$.Classificação') AS candidate,
        json_extract(j.value,'$.Trecho') AS excerpt,
        json_extract(j.value,'$.Parâmetros') AS tokens
 FROM studies s, json_each(s.snapshot,'$.result.rows') j
 WHERE s.kind='document';
INSERT INTO evidence_index SELECT * FROM document_lines;
CREATE TRIGGER index_document AFTER INSERT ON studies WHEN NEW.kind='document'
BEGIN
 INSERT INTO evidence_index SELECT * FROM document_lines WHERE study=NEW.id;
END;
CREATE TRIGGER remove_document AFTER DELETE ON studies WHEN OLD.kind='document'
BEGIN
 DELETE FROM evidence_index WHERE study=OLD.id;
END;
CREATE INDEX review_by_item ON findings(study,item,id);
PRAGMA user_version=3;
COMMIT;
