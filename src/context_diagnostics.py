"""Replay the four explicitly developmental status controls."""
import json
from pathlib import Path

from context_status import INSTRUCTION

CASES = [{'expected': 'out',
  'name': 'Meunier',
  'prompt': 'Classify only the stated availability of Meunier. Return one label. Examples: "X wird '
            'fehlen" -> out. "X wird nicht fehlen" -> none. "Wird X fehlen? Das wissen wir noch '
            'nicht" -> doubtful. "X ist wieder im Training" -> return. "X wird von Beginn an '
            'spielen" -> start_promise. Apply negation carefully.\n'
            'Passage: Thomas Meunier, der sich im Trainingslager verletzt hat. der wird uns auch '
            'in den nächsten Wochen nicht zur Verfügung stehen können.\n'
            'Label:',
  'raw': 'out',
  'text': 'Thomas Meunier, der sich im Trainingslager verletzt hat. der wird uns auch in den '
          'nächsten Wochen nicht zur Verfügung stehen können.'},
 {'expected': 'out',
  'name': 'Ryerson',
  'prompt': 'Classify only the stated availability of Ryerson. Return one label. Examples: "X wird '
            'fehlen" -> out. "X wird nicht fehlen" -> none. "Wird X fehlen? Das wissen wir noch '
            'nicht" -> doubtful. "X ist wieder im Training" -> return. "X wird von Beginn an '
            'spielen" -> start_promise. Apply negation carefully.\n'
            'Passage: Julian Ryerson wird uns mehrere Wochen nicht zur Verfügung stehen er hat '
            'sich leider am Innenband verletzt am Knie\n'
            'Label:',
  'raw': 'out',
  'text': 'Julian Ryerson wird uns mehrere Wochen nicht zur Verfügung stehen er hat sich leider am '
          'Innenband verletzt am Knie'},
 {'expected': 'none',
  'name': 'Müller',
  'prompt': 'Classify only the stated availability of Müller. Return one label. Examples: "X wird '
            'fehlen" -> out. "X wird nicht fehlen" -> none. "Wird X fehlen? Das wissen wir noch '
            'nicht" -> doubtful. "X ist wieder im Training" -> return. "X wird von Beginn an '
            'spielen" -> start_promise. Apply negation carefully.\n'
            'Passage: Müller wird nicht fehlen.\n'
            'Label:',
  'raw': 'none',
  'text': 'Müller wird nicht fehlen.'},
 {'expected': 'doubtful',
  'name': 'Müller',
  'prompt': 'Classify only the stated availability of Müller. Return one label. Examples: "X wird '
            'fehlen" -> out. "X wird nicht fehlen" -> none. "Wird X fehlen? Das wissen wir noch '
            'nicht" -> doubtful. "X ist wieder im Training" -> return. "X wird von Beginn an '
            'spielen" -> start_promise. Apply negation carefully.\n'
            'Passage: Müller wird fehlen? Das wissen wir noch nicht.\n'
            'Label:',
  'raw': 'doubtful',
  'text': 'Müller wird fehlen? Das wissen wir noch nicht.'}]


def main():
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    model, tokenizer = load('runs/context_model/pilot/model')
    results = []
    for case in CASES:
        question = INSTRUCTION.format(name=case['name'], text=case['text'])
        prompt = '<|im_start|>user\n' + question + '<|im_end|>\n<|im_start|>assistant\n'
        raw = generate(model, tokenizer, prompt=prompt, max_tokens=20,
                       sampler=make_sampler(temp=0), verbose=False)
        results.append({**case, 'prompt': question, 'raw': raw})
        print(case['name'], repr(raw), flush=True)
    destination = Path('runs/context_model/development/status_control_final.json')
    destination.write_text(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
