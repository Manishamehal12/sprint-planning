package com.sprint;

import java.io.BufferedReader;
import java.io.FileReader;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Map;

public class App {

    public static void main(String[] args) throws Exception {
        Map<String, ArrayList<double[]>> projects = new LinkedHashMap<>();

        BufferedReader reader = new BufferedReader(new FileReader("outputs/planner_input.csv"));
        String line = reader.readLine();
        while ((line = reader.readLine()) != null) {
            String[] parts = line.split(",");
            double[] row = {Double.parseDouble(parts[2]), Double.parseDouble(parts[3]), Double.parseDouble(parts[4])};
            if (!projects.containsKey(parts[1])) {
                projects.put(parts[1], new ArrayList<double[]>());
            }
            projects.get(parts[1]).add(row);
        }
        reader.close();

        int[] tasksPerSprint = {5, 8, 12};
        double modelTotal = 0;
        double baselineTotal = 0;
        int modelBetter = 0;
        int modelWorse = 0;
        int same = 0;
        int skipped = 0;

        for (String project : projects.keySet()) {
            ArrayList<double[]> rows = projects.get(project);
            int n = rows.size();
            double[] actual = new double[n];
            double[] predicted = new double[n];
            double[] baseline = new double[n];
            for (int i = 0; i < n; i++) {
                actual[i] = rows.get(i)[0];
                predicted[i] = rows.get(i)[1];
                baseline[i] = rows.get(i)[2];
            }

            for (int size : tasksPerSprint) {
                double capacity = baseline[0] * size;
                int[] model = plan(predicted, actual, capacity);

                int loSprints = -1;
                int loOver = 0;
                int hiSprints = -1;
                int hiOver = 0;
                for (double margin = 1.0; margin <= 6.0; margin += 0.01) {
                    double[] scaled = new double[n];
                    for (int i = 0; i < n; i++) {
                        scaled[i] = baseline[i] * margin;
                    }
                    int[] result = plan(scaled, actual, capacity);
                    if (result[0] <= model[0] && result[0] > loSprints) {
                        loSprints = result[0];
                        loOver = result[1];
                    }
                    if (result[0] >= model[0] && (hiSprints == -1 || result[0] < hiSprints)) {
                        hiSprints = result[0];
                        hiOver = result[1];
                    }
                }

                if (loSprints == -1 || hiSprints == -1) {
                    skipped++;
                    System.out.println(project + " (" + size + " typical tasks): not comparable");
                    continue;
                }

                double baselineOver = loOver;
                if (hiSprints > loSprints) {
                    baselineOver = loOver + (hiOver - loOver) * (double) (model[0] - loSprints) / (hiSprints - loSprints);
                }

                modelTotal += model[1];
                baselineTotal += baselineOver;
                if (model[1] < baselineOver - 0.5) {
                    modelBetter++;
                } else if (model[1] > baselineOver + 0.5) {
                    modelWorse++;
                } else {
                    same++;
                }
                System.out.println(project + " (" + size + " typical tasks): model " + model[0] + " sprints, "
                        + model[1] + " overcommitted | baseline at same sprint count: "
                        + String.format("%.1f", baselineOver) + " overcommitted");
            }
        }

        System.out.println();
        System.out.println("Total overcommitted sprints, model: " + String.format("%.0f", modelTotal));
        System.out.println("Total overcommitted sprints, baseline at same caution: " + String.format("%.1f", baselineTotal));
        System.out.println("Model better in " + modelBetter + " cases, worse in " + modelWorse
                + ", about equal in " + same + ", not comparable in " + skipped);
    }

    static int[] plan(double[] planned, double[] actual, double capacity) {
        int sprints = 1;
        int overloaded = 0;
        double plannedLoad = 0;
        double actualLoad = 0;

        for (int i = 0; i < planned.length; i++) {
            boolean sprintIsFull = plannedLoad > 0 && plannedLoad + planned[i] > capacity;
            if (sprintIsFull) {
                if (actualLoad > capacity) {
                    overloaded++;
                }
                sprints++;
                plannedLoad = 0;
                actualLoad = 0;
            }
            plannedLoad += planned[i];
            actualLoad += actual[i];
        }
        if (actualLoad > capacity) {
            overloaded++;
        }
        return new int[] {sprints, overloaded};
    }
}