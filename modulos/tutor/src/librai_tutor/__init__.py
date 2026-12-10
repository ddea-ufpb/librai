"""Agente que lê o resultado do reconhecedor e decide repetir ou avançar (ADR-0001).

A dica não é uma terceira decisão: é o conteúdo do retorno de uma repetição (B-02).
"""

from librai_tutor.contratos import Decision, Feedback, RecognitionResult
from librai_tutor.decisao import decide_next
from librai_tutor.feedback import ContextoFeedback, Redator, generate_feedback

__version__ = "0.0.0"

__all__ = [
    "ContextoFeedback",
    "Decision",
    "Feedback",
    "RecognitionResult",
    "Redator",
    "decide_next",
    "generate_feedback",
]
