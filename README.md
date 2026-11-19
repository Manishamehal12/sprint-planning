# Predictive Agile Sprint Planning and Effort Estimation

B.Tech capstone project, Galgotias University. Authors: Manisha Mehal and Himanshu Malviya.
This is the interim (MTE) stage, so all results are preliminary.

The project estimates the effort (story points) of Agile tasks from their title and description, explains the estimates, and uses them to simulate sprint planning.

## Folders

- data: the 16 project CSV files (story point data from the Deep-SE study, taken from the GPT2-SP repository)
- python: 01_explore.ipynb (exploration, baselines, XGBoost models, SHAP) and app.py (Streamlit demo)
- java/planner: the Java sprint planner (Maven project)
- outputs: predictions.csv, planner_input.csv, planner_results.txt, shap_mesos.png

## How to run

Python part (from the project folder):

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt

Then open python/01_explore.ipynb in VS Code, pick the venv kernel and use Run All.

Demo page:

    streamlit run python/app.py

Java planner (needs Java 17 or newer and Maven):

    mvn -q -f java/planner/pom.xml compile
    java -cp java/planner/target/classes com.sprint.App

## Preliminary results

- 23,313 issues from 16 projects, using the train, validation and test split supplied with the data
- On the test split, a per-project median baseline reached MAE 2.994 and per-project XGBoost reached MAE 3.179, so the model did not beat the baseline
- In a simulated sprint-planning comparison over 48 cases, plans built from the model's estimates overcommitted 722 sprints against about 689 for a baseline planned with the same caution; the difference comes mostly from one project (datamanagement)

## Limitations

- One public dataset; only the title and description are used as inputs
- Story points are subjective and not comparable across teams
- The dataset has no priority column, so task order in the file stands in for priority
- Sprints in the planner are simulated groups, not real sprints
- Explanations (SHAP) describe the model, not the true causes of effort