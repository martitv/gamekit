# Character sheet for modelling

From an accepted character picture to a strict-front A-pose with separate parts. Every job is paid through fal.ai (`fal-ai-generation`: needs a key and a yes): write the cost on the ticket. The supplied design is the authority. Where the prompt pages say "the user", that is you.

1. List the parts (body, paired items, accessories, hair), symmetry and pose.
2. Strict-front A-pose: [01a](character-prompts/01a_apose_front.md). Every later step uses this sheet.
3. Parts from it, same camera and pose: [body](character-prompts/02_parts_body.md), [paired](character-prompts/03_parts_paired.md), [accessories](character-prompts/04_parts_accessory.md), [hair](character-prompts/05_parts_hair.md). No new equipment.
4. Check each picture yourself against [08](character-prompts/08_3q_classifier.md), which also has the retry budget.
5. Only when the model needs them: [side and back](character-prompts/06_multiview.md), [three-view sheet](character-prompts/01b_character_sheet.md), [turntable](character-prompts/07_360_video.md).

Models: Nano Banana 3 at 2K for sheet and parts (`images.md` in the `fal-ai-generation` skill). Register with `--parent`. The mesh: `mesh.md` in the `fal-ai-generation` skill.
