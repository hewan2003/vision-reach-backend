-- Optional clinician feedback: the actual/expert-confirmed diagnosis for a
-- scan, submitted voluntarily from the mobile app's report screen. Used
-- later to evaluate/retrain the model -- not required for normal app usage,
-- so both columns are nullable and most rows will never have them set.
--
-- ground_truth_class_index follows the same scale as class_index for that
-- row's scan_type: 0-4 for 'dr' (No/Mild/Moderate/Severe/Proliferative DR),
-- 0-1 for 'glaucoma' (No Glaucoma/Glaucoma).

alter table public.predictions
  add column ground_truth_class_index int,
  add column ground_truth_submitted_at timestamptz;
