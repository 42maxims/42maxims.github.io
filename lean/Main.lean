import Maxims.Ranking.Eval

/-- `lake exe scores <path to data/maxims.json>`: prints the Lean model's scores as JSON. -/
def main (args : List String) : IO UInt32 := do
  let path := args.headD "../data/maxims.json"
  let txt ← IO.FS.readFile path
  match Lean.Json.parse txt >>= Maxims.Ranking.Eval.run with
  | .ok j => IO.println j.compress; pure 0
  | .error e => IO.eprintln s!"error: {e}"; pure 1
