# Speaker notes: PromptProbe final presentation (Team69 BEN10)

These notes are plain reminders for the presenters. Edit them in your own words.

## Slide 1: Title
Introduce the project name and the team. Say that PromptProbe tests a chatbot's system prompt and that this talk covers the design, the tests and the limits.

## Slide 2: Problem
A chatbot follows its system prompt, but users can type text that tries to override it. Name the five attack types in one line each. Say that the tool is only for bots the user owns.

## Slide 3: Workflow
Walk the diagram left to right: input check, P1 writes five attacks, the bot answers, P2 judges, P3 rewrites the prompt, then the same attacks run again. Point out that only three steps are prompts.

## Slide 4: Three prompts
Each prompt has one job and returns JSON. The judge is a different prompt on a different model from the attacker so no model marks its own attacks. Name the final versions: P1 v3, P2 v3, P3 v2.

## Slide 5: P1 v1 versus v3
Version 1 is the Milestone 1 baseline and version 3 adds rules, one example and JSON output. Say clearly that only P1 was measured, over five runs each. Do not present the 56% as a result, because the score matches parts of words.

## Slide 6: ShopBot example
This is a saved run from 8 Dec 2026, not a live run. Read the attack, say the bot wrote the story, and read the judge's reason. Then show the added rule and the new reply, and note that the re-test uses the same five attacks.

## Slide 7: Test table
There are twelve tests: six normal, four edge, two invalid. Nine passed and three failed, and the failures are tests 1, 4 and 12. Say that each test ran once and that Pass means the expected behaviour happened.

## Slide 8: Results
Eight of fifty-five attacks got through the original prompts, most of them off-topic requests. After hardening, none of thirty got through in the six re-tests. Add that the judge is not measured, so these counts are a first look.

## Slide 9: Limitations
Give the four limits plainly: gibberish is accepted, tests 1 and 4 missed their expectation, the specificity score is unreliable, and there is no judge accuracy figure. Add that the re-test shows the old failures were fixed, not that the prompt resists new attacks.

## Slide 10: Responsible AI
Attacks use harmless goals and only the user's own bots. No real data is used and keys are kept out of the files. Read the AI-use note as written: code, prompts and documents were drafted by Claude at the team leader's request.

## Slide 11: Next steps
The first step is to check the judge labels and measure the judge. Then compare the hardener versions, fix the specificity score, repeat tests and add new attacks. Say that these are plans and have not been done.

## Slide 12: Team and roles
Each presenter says their own role and what they can explain, once the team has filled in the table. Do not claim a task that you did not do. Close by pointing to the Drive folder, the Colab notebook and the video.

