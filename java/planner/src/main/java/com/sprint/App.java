package com.sprint;

import java.io.BufferedReader;
import java.io.FileReader;
import java.util.ArrayList;

public class App {

    public static void main(String[] args) throws Exception {
        String project = "appceleratorstudio";
        double capacity = 30;

        ArrayList<Double> actual = new ArrayList<>();
        ArrayList<Double> predicted = new ArrayList<>();
        ArrayList<Double> baseline = new ArrayList<>();

        BufferedReader reader = new BufferedReader(new FileReader("outputs/planner_input.csv"));
        String line = reader.readLine();
        while ((line = reader.readLine()) != null) {
            String[] parts = line.split(",");
            if (parts[1].equals(project)) {
                actual.add(Double.parseDouble(parts[2]));
                predicted.add(Double.parseDouble(parts[3]));
                baseline.add(Double.parseDouble(parts[4]));
            }
        }
        reader.close();

        System.out.println("Project: " + project + ", tasks: " + actual.size() + ", capacity: " + capacity);
        plan("Planned with predicted effort", predicted, actual, capacity);
        plan("Planned with baseline effort", baseline, actual, capacity);
        plan("Planned with actual effort (ideal)", actual, actual, capacity);
                for (double margin = 1.0; margin <= 1.31; margin += 0.05) {
            ArrayList<Double> safer = new ArrayList<>();
            for (double value : baseline) {
                safer.add(value * margin);
            }
            plan("Baseline x " + String.format("%.2f", margin), safer, actual, capacity);
        }
        }

    static void plan(String name, ArrayList<Double> planned, ArrayList<Double> actual, double capacity) {
        int sprints = 1;
        int overloaded = 0;
        double totalOvershoot = 0;
        double plannedLoad = 0;
        double actualLoad = 0;

        for (int i = 0; i < planned.size(); i++) {
            boolean sprintIsFull = plannedLoad > 0 && plannedLoad + planned.get(i) > capacity;
            if (sprintIsFull) {
                if (actualLoad > capacity) {
                    overloaded++;
                    totalOvershoot += actualLoad - capacity;
                }
                sprints++;
                plannedLoad = 0;
                actualLoad = 0;
            }
            plannedLoad += planned.get(i);
            actualLoad += actual.get(i);
        }
        if (actualLoad > capacity) {
            overloaded++;
            totalOvershoot += actualLoad - capacity;
        }

        double averageOvershoot = 0;
        if (overloaded > 0) {
            averageOvershoot = totalOvershoot / overloaded;
        }
        System.out.println(name + ": " + sprints + " sprints, " + overloaded
                + " overcommitted, average overshoot " + String.format("%.1f", averageOvershoot));
    }
}