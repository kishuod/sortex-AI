import os

from src.application.use_cases.index_document import IndexDocumentUseCase
from src.infrastructure.external.embedding.factory import EmbeddingServiceFactory
from src.infrastructure.persistence.database import Database
from src.infrastructure.persistence.repositories import (
    DocumentChunkRepository,
    DocumentRepository,
    ExtractionRepository,
    ReviewRepository,
)


def main() -> None:
    database = Database(os.environ["DATABASE_URL"])
    embedding_service = EmbeddingServiceFactory.create()
    session = database.get_session()
    indexed = 0
    skipped = 0
    failed = 0

    try:
        document_repository = DocumentRepository(session)
        documents = document_repository.list(limit=500)

        for document in documents:
            try:
                extraction_repository = ExtractionRepository(session)
                if not extraction_repository.get_by_document_id(document.id):
                    skipped += 1
                    print(
                        f"Skipped {document.original_filename}: "
                        "no extraction is available"
                    )
                    continue

                use_case = IndexDocumentUseCase(
                    document_repository=document_repository,
                    extraction_repository=extraction_repository,
                    review_repository=ReviewRepository(session),
                    chunk_repository=DocumentChunkRepository(session),
                    embedding_service=embedding_service,
                )
                counts = use_case.execute(document.id)
                session.commit()
                indexed += 1
                print(
                    f"Indexed {document.original_filename}: "
                    f"parents={counts['parents']}, children={counts['children']}"
                )
            except Exception as error:
                session.rollback()
                failed += 1
                print(f"Failed {document.original_filename}: {error}")

        print(
            "Backfill complete: "
            f"indexed={indexed}, skipped={skipped}, failed={failed}"
        )
        if failed:
            raise SystemExit(1)
    finally:
        session.close()


if __name__ == "__main__":
    main()
