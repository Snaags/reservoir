
### Damn Electricity usage optimisation

I have a problem I would like to model. This is you have a water resivour for the water supply. Each day we can choose for the next day when to turn on the pump and raise the level of the water. However this costs money as it takes Electricity to power the pump. Each day we get the prices for the Electricity for each 30 minute interval in the next day. We want to minimize this cost. The constraints are that the water level must stay between some min,max bounds. We cannot breach these. Each day the amount drained from the resivour is somewhat uncertain (i.e. not know to us) as it is based on demand. We want to decide what is the optimal schedule to use to maintain the water level within the bounds at the lowest Electricity cost. 


# Some broader context + future considerations
- The problem will eventually be generalised to many dams all with there own configuration. i.e. pump size, demain capacity etc.
- I am thinking about two possible ways of tackling this problem. 1. as an optimal control problem with forcasting for demain and Electricity cost over some horizon. or 2. A simple RL formulation where the demand and Electricity feature are passed directly with the current dam state and a policy is learned directly. Probably we will try both but starting with the optimal control. 
- To begin we will need to probably just sample values for demand and electricity costs from a distribution but we will use this with historical replay eventually so we should design this with that in mind. 
- We will also want to visualise this to a none-technical audiance eventually so having the results of testing / training be output in a format where they could be 'replayed' in a small javascript web app visualising the various dam levels over time would be good. 
