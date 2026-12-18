"""Score a deployment on four pairs the optimizers never see."""

import sys

from task import messages

import cmpnd

deployment_id = sys.argv[1]
testset = messages(["schedule", "purchase", "order", "transfer"])
correct = 0
with cmpnd.Client() as client:
    for row in testset:
        prediction = client.run_deployment(deployment_id, email=row.email)
        correct += prediction.is_phishing["value"] == row.is_phishing
print(f"{deployment_id}: {correct}/{len(testset)} correct")
