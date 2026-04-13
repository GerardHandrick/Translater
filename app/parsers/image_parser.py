"""Parser for image files with OCR.

Uses pytesseract for text extraction. Reconstruction overlays
translated text on the image.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.parsers.base import FileParser, TextSegment, TranslatableDocument

logger = logging.getLogger(__name__)


class ImageParser:
    """Parses image files using OCR, extracting text blocks with positions."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        try:
            import pytesseract
        except ImportError:
            raise ImportError(
                "pytesseract is required for image parsing. "
                "Install it with: pip install pytesseract"
            )

        image = Image.open(str(file_path))
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)

        segments = []
        current_block = -1
        current_text_parts = []
        current_bbox = None
        seg_index = 0

        for i in range(len(data["text"])):
            text = data["text"][i].strip()
            block_num = data["block_num"][i]

            if block_num != current_block:
                # Save previous block
                if current_text_parts and current_bbox:
                    full_text = " ".join(current_text_parts)
                    if full_text.strip():
                        segments.append(
                            TextSegment(
                                id=f"block.{seg_index}",
                                text=full_text,
                                metadata={
                                    "type": "ocr_block",
                                    "x": current_bbox[0],
                                    "y": current_bbox[1],
                                    "w": current_bbox[2],
                                    "h": current_bbox[3],
                                },
                                translatable=True,
                            )
                        )
                        seg_index += 1

                current_block = block_num
                current_text_parts = []
                current_bbox = None

            if text:
                current_text_parts.append(text)
                x, y = data["left"][i], data["top"][i]
                w, h = data["width"][i], data["height"][i]
                if current_bbox is None:
                    current_bbox = [x, y, w, h]
                else:
                    current_bbox[2] = max(
                        current_bbox[0] + current_bbox[2], x + w
                    ) - current_bbox[0]
                    current_bbox[3] = max(
                        current_bbox[1] + current_bbox[3], y + h
                    ) - current_bbox[1]

        # Save last block
        if current_text_parts and current_bbox:
            full_text = " ".join(current_text_parts)
            if full_text.strip():
                segments.append(
                    TextSegment(
                        id=f"block.{seg_index}",
                        text=full_text,
                        metadata={
                            "type": "ocr_block",
                            "x": current_bbox[0],
                            "y": current_bbox[1],
                            "w": current_bbox[2],
                            "h": current_bbox[3],
                        },
                        translatable=True,
                    )
                )

        return TranslatableDocument(
            segments=segments,
            file_metadata={
                "source_path": str(file_path),
                "size": image.size,
                "format": image.format,
            },
            raw_handle=str(file_path),
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        image = Image.open(document.raw_handle).copy()
        draw = ImageDraw.Draw(image)

        for seg in document.segments:
            if seg.id not in translations:
                continue

            meta = seg.metadata
            x, y = meta["x"], meta["y"]
            w, h = meta["w"], meta["h"]

            # White-out the original text area
            draw.rectangle([x, y, x + w, y + h], fill="white")

            # Calculate font size to fit the box
            fontsize = max(10, int(h * 0.7))
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", fontsize)
            except (OSError, IOError):
                font = ImageFont.load_default()

            # Draw translated text
            draw.text((x, y), translations[seg.id], fill="black", font=font)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img_format = document.file_metadata.get("format", "PNG")
        image.save(str(output_path), format=img_format or "PNG")
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
