import json
from typing import Any, Dict, Optional

from openai import OpenAI

from .base import LLMAnswerResult, LLMExtractionResult, LLMService


class OpenAIService(LLMService):
    """OpenAI-compatible LLM implementation."""

    def __init__(
        self,
        api_key: str,
        model: str = "deepseek-v4-flash",
        base_url: str = "https://api.deepseek.com",
    ):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        self.model = model

    def extract_fields(
        self,
        text: str,
        document_type: str,
        schema: Dict[str, Any],
        layout_context: Optional[str] = None,
    ) -> LLMExtractionResult:
        """Extract structured fields using an OpenAI-compatible API."""
        prompt = self._build_prompt(
            text,
            document_type,
            schema,
            layout_context,
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert at extracting structured "
                            "data from logistics documents."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )

            if (
                not response.choices
                or not response.choices[0].message.content
            ):
                raise ValueError("Empty response from LLM")

            result_json = json.loads(
                response.choices[0].message.content
            )

            structured_data = result_json.get("data", {})
            confidence_scores = result_json.get("confidence", {})

            metadata = {
                "model": self.model,
                "provider": "deepseek",
                "tokens_used": (
                    response.usage.total_tokens
                    if response.usage
                    else 0
                ),
            }

            return LLMExtractionResult(
                structured_data=structured_data,
                confidence_scores=confidence_scores,
                metadata=metadata,
            )

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Failed to parse JSON response: {error}"
            ) from error
        except Exception as error:
            raise ValueError(
                f"DeepSeek API error: {error}"
            ) from error

    def answer_question(self, question: str, context: str) -> LLMAnswerResult:
        """Answer a user question from the supplied document records."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You answer questions about logistics documents. "
                            "Use only the supplied records. Never invent values. "
                            "Return JSON with keys answer and source_indexes. "
                            "source_indexes must contain the record numbers that "
                            "directly support the answer. If the answer is absent, "
                            "say that no matching information was found and return "
                            "an empty source_indexes array. Answer in the language "
                            "used by the user."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Question:\n{question}\n\n"
                            f"Document records:\n{context}"
                        ),
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
            )
            if not response.choices or not response.choices[0].message.content:
                raise ValueError("Empty response from LLM")

            payload = json.loads(response.choices[0].message.content)
            answer = str(payload.get("answer", "")).strip()
            raw_indexes = payload.get("source_indexes", [])
            source_indexes = []
            if isinstance(raw_indexes, list):
                for value in raw_indexes:
                    try:
                        source_indexes.append(int(value))
                    except (TypeError, ValueError):
                        continue

            return LLMAnswerResult(
                answer=answer or "未找到相关单据或字段。",
                source_indexes=source_indexes,
                metadata={
                    "model": self.model,
                    "provider": "deepseek",
                    "tokens_used": (
                        response.usage.total_tokens if response.usage else 0
                    ),
                },
            )
        except json.JSONDecodeError as error:
            raise ValueError(f"Failed to parse answer JSON: {error}") from error
        except Exception as error:
            raise ValueError(f"DeepSeek API error: {error}") from error

    def _build_prompt(
        self,
        text: str,
        document_type: str,
        schema: Dict[str, Any],
        layout_context: Optional[str] = None,
    ) -> str:
        """Build the structured extraction prompt."""
        schema_str = json.dumps(
            schema,
            indent=2,
            ensure_ascii=False,
        )

        if layout_context:
            document_section = (
                "Document (layout-aware):\n"
                f"{layout_context}"
            )
            layout_hint = (
                "\nKey-value pairs like 'Field: Value' directly map "
                "to fields. Table rows map to line-item arrays."
            )
        else:
            document_section = (
                "Document Text:\n"
                f"{text[:4000]}"
            )
            layout_hint = ""

        return f"""Extract structured data from the following {document_type} document text.

{document_section}

Expected Schema:
{schema_str}

Return a JSON object with:
- "data": Object containing extracted fields matching the schema
- "confidence": Object with confidence scores (0.0-1.0) for each field

For missing fields, use null. For confidence, estimate based on clarity of the information in the text.{layout_hint}"""
