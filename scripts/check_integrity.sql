-- Consulta de integridade do QS-01 (qualidade.md): toda sessão precisa ter
-- current_position igual ao número de sign_outcome gravados para ela (REQ-30).
-- Uso: sqlite3 librai.db < scripts/check_integrity.sql
-- Saída vazia = banco íntegro. Cada linha devolvida é uma sessão inconsistente.
-- Limite: cobre só o invariante posição × resultados definido em QS-01. Uma tentativa
-- REPEAT gravada sem incremento de version não deixa sign_outcome e não é detectada
-- aqui; esse caso é protegido pela transação única de record_attempt (REQ-30, ADR-0003).
SELECT ps.id,
       ps.current_position,
       COUNT(so.sign_id) AS outcomes
FROM practice_session AS ps
LEFT JOIN sign_outcome AS so ON so.session_id = ps.id
GROUP BY ps.id, ps.current_position
HAVING ps.current_position <> COUNT(so.sign_id)
ORDER BY ps.id;
