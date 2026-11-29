# UI design

Reference screens for the review UI. Copy the layout, wording and what each screen shows.
Numbers in them are samples: real ones come from the eval run.

| File | Screen | Build order |
| --- | --- | --- |
| `Main.dc.html` | Needs you: orders waiting for a decision, with one order's detail | 1 |
| `Pipeline.dc.html` | Activity: what the overnight run did, step by step | 2 |
| `Eval.dc.html` | Accuracy: date-only rule vs agent on the test emails | 3 |
| `AllOrders.dc.html` | All orders: every open order, sorted by spare days | 4 |
| `Ops.dc.html` | Health: draft acceptance, cost, speed, kill line | 5 |

`canvas.json` lists the screens in order. Each `.dc.html` is a Design canvas page; read it as HTML and
ignore the `support.js` line.
