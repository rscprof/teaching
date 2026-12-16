#!/usr/bin/python
#TODO: сделать скрипт с минимизацией числа повторений вариантов
import random
import numpy
loading_problems = ["1","2_1","2_2","3","4_1","4_2","5"]
COUNT=35


problems_variants={}
problems_preambles={}
with open('teor.txt') as f:
    theor_questions = f.read().split('\\item')
theor_questions.pop(0)
with open('practice.txt') as f:
    practice_tasks = f.read().split('\\item')
practice_tasks.pop(0)
#for id_problem in loading_problems:
#  with open ('problem'+id_problem+'.txt') as f:
#    problems_variants[id_problem]=f.read().splitlines()
#  with open ('problem'+id_problem+'_common.txt') as f:
#    problems_preambles[id_problem]=f.read()
with open('template.tex') as f: 
  template=f.read()
with open('template_common.tex') as f:
  template_common=f.read()

#type_problems={}
#for id_problem in loading_problems:
#  if id_problem[0] in type_problems.keys():
#    type_problems[id_problem[0]]=type_problems[id_problem[0]]+1
#  else:
#    type_problems[id_problem[0]]=1

count_theor_quest = len(theor_questions)
count_practice_tasks = len(practice_tasks)

random.seed()

practice_choices = numpy.random.permutation(practice_tasks)[:COUNT]

theor_choices=[]
for i in range(0,count_theor_quest-1):
    for j in range(i+1,count_theor_quest):
        theor_choices.extend([(i,j)])

theor_choices = numpy.random.permutation(theor_choices)[:COUNT]

random.seed()

string_tasks=''


#problems_choices={}
#for num_task in type_problems.keys():
#  arr=[]
#  count_subtask = type_problems[num_task]
#  if count_subtask==1:
#    arr = list(map(lambda x:[x,problems_preambles[num_task]], problems_variants[num_task]))
    
#  else:
#    for num_subtask in range(1,type_problems[num_task]+1):
#      arr.extend( list(map(lambda x:[x,problems_preambles[num_task+'_'+str(num_subtask)]],problems_variants[num_task+'_'+str(num_subtask)])))
#  arr2=[]
#  count=COUNT
#  while (count>0):
#    if count>len(arr):
#      arr2.extend(numpy.random.permutation(arr))
#    else:
#      arr2.extend(numpy.random.permutation(arr)[:count])
#    count-=len(arr)
#  problems_choices[num_task]=arr2


for num_variant in range(1,COUNT+1):
  template_local = template
#  template_local = template_local.replace('|NUMBER|',str(num_variant))
#  for num_task in type_problems.keys():
#    count_subtask = type_problems[num_task]
#    if count_subtask==1:
#      num_subtask=1
#      id_problem = num_task
#    else:
#      num_subtask = random.randrange(1,type_problems[num_task]+1)
#      id_problem = num_task+'_'+str(num_subtask)
#    tn = random.randrange(0,len(problems_variants[id_problem]))
    
#    str_task = problems_choices[num_task][num_num_variant-1][1]
  template_local = template_local.replace('|PROBLEM_1|',theor_questions[theor_choices[num_variant-1][0]]).replace('|PROBLEM_2|',theor_questions[theor_choices[num_variant-1][1]]).replace('|PROBLEM_3|',practice_choices[num_variant-1])
  string_tasks+=template_local

template_common=template_common.replace('|INCLUDE|',string_tasks)
print (template_common)

