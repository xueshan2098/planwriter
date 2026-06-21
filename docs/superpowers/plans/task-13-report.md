# Task 13: PPTX Generation Service

## Summary
Implemented PPTX generation service and API endpoint.

## Files Created
- `F:/my-project/backend/app/services/docgen/pptx.py` - PPTXGenerator class that creates presentations using python-pptx

## Files Modified
- `F:/my-project/backend/app/api/doc.py` - Added import of PPTXGenerator and the `/api/doc/generate/pptx` POST endpoint

## PPTXGenerator Details
- Creates widescreen presentations (13.333" x 7.5")
- Generates title slide with project name and version
- Generates a table of contents slide
- Generates 6 content section slides: 项目概述, 需求分析, 技术方案, 实施计划, 预算与效益, 风险评估
- Supports optional LLM summarizer for section content generation
- Saves output to `{OUTPUTS_DIR}/{session_id}/{project_name}v{version}.pptx`

## API Endpoint
- `POST /api/doc/generate/pptx` - Creates a DocTask record, runs PPTX generation, returns task_id and result_path
- Query params: `session_id`, `project_name`, `version` (default 1)
- Auth: Bearer token via `get_current_user` dependency

## Dependencies
- python-pptx (already installed)

## Verification
```python
from app.services.docgen.pptx import PPTXGenerator  # OK
from app.api.doc import router  # Routes: /api/doc/generate/word, /api/doc/generate/pptx, /api/doc/task/{task_id}, /api/doc/download/{task_id}
```
