# LinkedIn post — SignGuard AI (ready to publish, attach media/presentation.mp4)

A faded STOP sign at night is an accident waiting to happen. Today I built the tool that finds it before a driver has to.

SignGuard AI audits every road sign on a corridor and answers the three questions a maintenance team actually has: how visible is each sign, what exactly is wrong with it, and which repairs protect the most drivers first within a limited crew budget?

How it works: each sign gets a 0–100 visibility score from contrast, occlusion, tilt, night reflectivity, graffiti and distance — with an uncertainty estimate, and honest abstention when a sign is too small or too covered to judge, instead of a guessed score. Defects are flagged multi-label (faded, occluded, tilted, damaged, missing reflectivity) and benchmarked against ground truth. Then comes the part most demos skip: risk ranking by defect severity × sign criticality × traffic, so a hidden STOP or school-crossing sign always outranks a faded tourist sign, and budget selection checked against an exact knapsack optimum, ending in a crew route ordered by km marker.

Measured on a seeded synthetic corridor of 240 signs over 60 km (labelled honestly — no real camera data yet): defect detection precision 0.736, recall 0.891, F1 0.806, with 92.5% coverage and 18 signs sent for recheck rather than guessed. It found 117 defective signs; the top risk was a STOP sign at km 36.13 with visibility 49.3. A 40 crew-hour budget repairs 29 signs and covers 49.5% of total risk, and the fast greedy plan lands within 0.74% of the exact optimum. 40/40 tests pass, pure Python, offline, ~21 ms.

Most sign-recognition projects stop at naming the sign. The scarce skill here is the decision layer after detection: uncertainty-aware scoring and budget-defensible repair triage that a district office can actually run.

Simple summary: imagine driving at night and a STOP sign is so faded or hidden behind branches that you never see it. SignGuard checks every sign on the road, marks the ones drivers cannot see properly, and tells the repair team which ones to fix first so their limited time prevents the most accidents.

آسان الفاظ میں: رات کو گاڑی چلاتے ہوئے اگر STOP کا نشان اتنا پھیکا ہو یا درختوں کے پیچھے چھپا ہو کہ نظر ہی نہ آئے تو حادثہ ہو سکتا ہے۔ سائن گارڈ سڑک کے ہر نشان کی جانچ کرتا ہے، وہ نشان بتاتا ہے جو ڈرائیور کو صاف نظر نہیں آتے، اور مرمت کرنے والی ٹیم کو بتاتا ہے کہ پہلے کون سے نشان ٹھیک کریں تاکہ محدود وقت میں سب سے زیادہ حادثے روکے جا سکیں۔

Code, charts, dashboard and demo videos: https://github.com/AhmadFarazKha/signguard-ai

I'm Ahmad Faraz Khan, a Senior Full-Stack AI Engineer in Islamabad/Rawalpindi, Pakistan, open to AI Engineer, Computer Vision, Machine Learning and Full-Stack AI roles — on-site in Islamabad, Rawalpindi and across Pakistan, and remote worldwide. I build practical AI systems in Python, LangGraph, MCP, YOLO/OpenCV, FastAPI, Laravel and React, and I ship measured proof, not claims.

#ComputerVision #RoadSafety #SignDetection #SmartCities #Python #AIEngineer #MachineLearning #ArtificialIntelligence #OpenCV #YOLO #EdgeAI #BuildInPublic #OpenSource #DataDriven #PublicSafety #Transportation #RemoteJobs #PakistanTech #Islamabad #Rawalpindi
