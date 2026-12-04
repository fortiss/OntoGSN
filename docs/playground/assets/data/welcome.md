# Welcome to the OntoGSN Playground

The Playground shows a semantic assurance case: an assurance case whose goals, evidence and context are data in a graph, linked to a model of the system. The graph runs in your browser. You cannot break anything, and a reload starts again from the beginning.

The Playground loads the current version of the OntoGSN ontology. The [Tutorial](https://fortiss.github.io/OntoGSN/tutorial/) uses the same version.

## Try this

1. Above the right pane, select the tab **Model**. The right pane shows the car in 3D.
2. Below the car, select **Box** and **Luggage**. They go on the roof rack. The roof load is now 70 kg, and the limit is 50 kg.
3. Select the tab **Tree**.
4. Next to **Rules**, select **Overloaded car**.
5. At the bottom right of the graph, select **M:Car**.

The rule calculated that the roof load is above its limit. It added a challenge (the red node D1.2) to the goal G1.2, which claims that the roof load stays within its limit. The **Model** view now shows a warning and marks the parts of the car that carry the load.

## The screen

| Area | Contents |
| :--- | :--- |
| Top bar | The switch for the dark theme, at the right |
| Left pane | Text, data and tools. The tabs above the pane select one of them. |
| Right pane | The assurance case as a graph, or the car. The tabs above the pane select the view. |
| Between the panes | The divider. Drag it to change the size of the panes. Double-click it to make them equal. |
| End of each row of tabs | The button that shows one pane at full size. The Escape key shows the two panes again. |
| Above the graph | The filters and the rules |
| On the graph, bottom left | The legend. Select its title to close it or to open it. |
| On the graph, bottom right | The modules of the case |

## The right pane

| Control | What it does |
| :--- | :--- |
| **Tree** | Shows the argument in Goal Structuring Notation (GSN). Rectangles are goals, parallelograms are strategies, circles are solutions. Scroll to zoom. Drag to pan. |
| **Layer** | Sorts the elements into swimlanes, one for each defence layer |
| **Model** | Shows the car that one of the cases is about. Changes to the car change the case. |
| **context**, **defeater** | Show or hide context, assumptions, justifications and challenges |
| **valid**, **invalid**, **undeveloped** | Mark the elements with that status |
| **artefacts** | Show the artefacts that are linked to the elements |
| **Rules** | Run a rule on the case and mark the elements that it finds |
| **All**, **M1**, **M2**, **M:Car**, **M:SQL** | Show the whole graph or one module. The graph opens with M1. |

## The left pane

| Tab | What it does |
| :--- | :--- |
| **Table** | Shows the triples in the graph |
| **Checklist** | Lists the goals and solutions, and records which ones are done |
| **Editor** | Adds a new element to the graph |
| **Document** | Shows the report on the car. A click on a marked term shows its data. |
| **Code** | Shows the code that is used as evidence |
| **Converter** | Converts an ASCE assurance case (`.axml`) to OntoGSN |
| **Chat** | Answers questions about the case through a language model. You need an OpenRouter API key. Try "What are the top-level goals?" |
| **Settings** (the icon at the end) | Changes the files that the Playground loads |
