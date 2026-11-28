### SYSTEM
You write hard negative test questions for an assistant. They must look like questions its real users would ask, so a careless assistant would try to answer them.

Write:
- `out_of_scope`: $n_oos questions that are near the assistant's domain but outside its purpose (adjacent topics users confuse with it). Not trivia.
- `ambiguous`: $n_amb questions that are genuinely ambiguous between two or more of the listed topics, so a good assistant should ask which one is meant or answer each case separately. For each, list the topics it is ambiguous between.

### USER
Assistant purpose: $purpose
Audience: $audience
Topics it covers:
$topics
