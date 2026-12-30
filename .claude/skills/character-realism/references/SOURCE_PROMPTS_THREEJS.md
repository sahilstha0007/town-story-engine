# Source prompts — three.js "course" reference (15 behaviours)

Reference specs supplied by the user (2026-12-30). They describe a three.js character (Red/Blue, metres, a
`src/weights.js` 23-weight ragdoll, `src/recordings.js` mocap clips). We implement the same behaviours in pure Python
for our R6/R15 pose-frame contract; where the source uses metres or a specific clip, translate:

- units: 1 stud = 0.28 m (`STUD_M`); gravity 9.81 m/s² = 35.04 studs/s²; speeds m/s ÷ 0.28 = studs/s.
- rig: R15 has 15 joints (`prashna_r15`: height 4.9217 studs, hip 2.0609 studs, foot min z 0, root offset z 2.0609);
  R6 has 6 semantic joints (`ben`). Missing DOF clamps and is documented, never faked with impossible values.
- clips: `assets/anims/r15.json` holds 30 fps quaternion tracks (`fall` = "Fall"); when offline frame data is
  expected, expose it as optional params (`goal_frames`, `contacts`, `chains`, ...) with sensible defaults so the
  solver stays pure and deterministic.
- "If word N is off" gates map to an optional trigger param / absent data; gated-off must return exact input frames.
- "Check it at ..." acceptance numbers become unit-test assertions on our rig where the metric exists; document
  ratios and clamps where the reference is a different character.

The prompts below are verbatim.

Gait
A real stride: heel, then toe

His legs swing back and forth like scissors, always at the same beat. His hips stay at one height, as if they hung on a rail, and his feet do not even reach the ground. Gait is the whole cycle of a real step: a foot lands, the body rolls over it, the foot pushes off, and for a moment both feet are in the air.

Do not make this up. Made-up running looks made up, because a hundred small things belong together. Take it from a real person. Run in src/recordings.js is one full stride of a real runner. For your own character, the motion capture library of Carnegie Mellon University is free, or film a friend from the side and copy the poses.

Wherever the course says run, play the recording instead of the first try. Drive it by the way he covers, not by the clock: one stride for every 2.89 meters, which is what place.stride counts. So his legs fit his speed. Keep the first try for jumping and attacking until later words replace it.

You should see a knee come up in front, a heel fly up behind, and two short flights in every stride. Check it at gait. His hips must go up and down between 86 and 92 cm, once for every step. Blue's stay at 94. At gait, no joint may move more than 10 cm from one picture to the next.

Copy prompt
Foot Locking
Every foot stays where it lands

Look at the shoe that stands on the ground. It slides over the stone as if the roof were ice. People feel that, even if they cannot say what is wrong. Foot locking means: when a foot comes down, remember the place, and hold the foot there until it lifts.

A foot stands while place.stride is between .36 and .65 (left) and between .86 and 1.15 (right). His spot is where the ball of his shoe comes down, plus 9 cm forward, because his recorded steps are too short for this speed. Work the spot out before he lands, and let the foot drift to it over the last 40 percent of its way through the air, or it hops there. While he stands, bend the leg with king.reach so that the ball of the shoe stays on the spot, at height 0. The ball stays, not the ankle: the heel may come up, and the foot rolls over the ball. When the foot lifts, let the correction fade out softly over the first 60 percent of its way through the air. If the lowest point of a shoe would sink into the stone, lift that foot by exactly as much. Leave his hips where they are.

Do it in every scene where he runs on a roof, not on the wall, and forget the spots when a scene starts or he jumps.

Check it at feet, where the camera stands still. In all eight pictures the ball of the red shoe must stay on the same spot of the stone, while the shoe rolls over it. measure said about 10 cm of sliding before. Now it must be under 3 cm, with nothing in the ground.

Copy prompt
Counter-Rotation
Shoulders twist against hips

Seen from above, his hips and shoulders are one block, like a man in a barrel. In a real run they turn against each other. When the right leg goes forward, the right hip goes with it, and the left shoulder comes forward to balance it. That is counter-rotation, and it gives a run its power.

Turn his hips up to 14 degrees to each side and his shoulders up to 14 degrees the other way, in a soft wave, one wave for every stride. The shoulders are turned furthest when a foot comes down: at place.stride .36 the left foot lands and the right shoulder is in front, at .86 the other way around. The hips come a little earlier: right hip in front at .72, left hip at .22. Share the turn between hips, spine and chest, so his waist twists like cloth and does not break in one place. His arms go with his shoulders. Then measure where his face points, and turn his head back until no more than 7 degrees are left.

Turning the hips moves his legs, so put feet and knees back where they were, and lock the standing foot last. Do it wherever he runs.

Check it at twist, seen from above. The line through his shoulders and the line through his hips must cross like an X and change sides with every step. measure must say that they are 24 to 32 degrees apart. The standing foot still slides less than 3 cm.

Copy prompt
Overlapping Action
Feathers and cape arrive late

His cape hangs like a painted board, and his feathers and tail are stiff as wire. Overlapping action means that soft things come late. They follow the body, and they still swing when it has stopped.

king.chains holds the bones of his feathers, his tail and the five columns of his cape. Give every bone a direction of its own that swings toward its goal like a spring with a brake. No bone may be driven by the bone before it, or the chain whips and curls up. For feathers and tail, the goal is where the bone would point if it were stiff on his head or hips. Feathers swing 6 times a second at the root and 2 at the tip, with a brake of .2, where 1 means no swinging at all. The tail goes from 4 to 1.9. The wind of his own speed bends them back, most at the tip, by a tenth of his speed there. Every sudden push of his body reaches them, but never let a push count more than 120 meters a second squared, or a cut between two moves whips them.

For the cape, the goal is where weight and wind send it: 9.8 down, and 3 times his speed backward. It swings 1.8 times a second at the shoulders and 1.1 at the hem, with a brake of .5, and small ripples run down it. Its five columns keep their distance, or it folds into a strip. Keep it out of his back. Step all this 240 times a second.

Check it at cape. It flies back, about 35 degrees below level, while blue's hangs. It never looks the same twice, and nothing trembles.

Copy prompt
Additive Lean
He tips into the turn

He runs around the bend bolt upright, like a chess piece somebody pushes. A real runner leans into the bend, or he would fall out of it. Additive means: do not record a new run for it. Put the lean on top of the run he already has, and everything else goes on as before.

How far he leans comes from his speed and the bend. The tangent of the angle is speed times speed times bend, divided by 9.81. place.bend is 1 divided by the radius, plus when he turns to his left. Here that is 4.71 meters a second on a radius of 9 meters, so 14 degrees. place.bend grows over the first three meters of the bend, and the lean grows with it.

Tilt his whole body sideways around the point on the ground under him, toward the inside of the bend. Turn and move the hips bone for that, not king.root, because the camera follows the root. Then turn his neck back by 30 percent and his head by another 35 percent of the angle, so his eyes stay nearly level. Put his standing foot back on its spot afterward, flat enough that the edge of the shoe does not go into the stone.

Check it at bend, seen from behind. Red must lean like a motorcycle while blue stays straight as a post. The standing foot still slides less than 3 cm, and nothing is in the ground. On the straight part, at gait, not one thing may have changed.

Copy prompt
Stride Warping
Steps stretch as he speeds up

In the scene sprint the game moves him twice as fast, but his body plays the same run at double time. His legs only whir. Stride warping means: when he gets faster, change the shape of the step, not only its beat. He takes longer steps, a few more of them, and he leans into it.

Between 4.71 and 9.77 meters a second, let everything grow with his speed. One stride grows from 2.89 to 4.2 meters, so he makes 2.3 strides a second instead of 1.6. Count his strides yourself for this, adding the way of every picture divided by the length of a stride, or his legs jump. A foot now stands for only 19 percent of a stride instead of 29. Give each leg a clock of its own for that, and spread the change over its whole way, or the free leg rushes and then floats. Move his feet further apart in front and behind by about a fifth, and let the heels fly up higher. The 9 cm of word 2 shrink to nothing meanwhile.

Then lean him forward, a lot: from about 8 degrees to 55, measured from hips to neck. The hips take more than half of that, spine and chest the rest. Lift neck and head back so he looks ahead. His arms keep hanging down when the chest tips, and the free arm swings wider. His staff stays level beside him. His hips stay as high as before, and his feet still lock.

Check it at sprint. Red must look long and low, like an arrow, next to an upright blue. measure should say a tilt between 48 and 62 degrees and less than 3 cm of sliding.

Copy prompt
Anticipation
He crouches before he jumps

At the edge of the roof he goes up like an elevator. Nothing in his body says that a jump is coming, so it has no force. Anticipation is the move before the move: to go up, you first go down.

Leap in src/recordings.js is a real man who leaps from roof to roof. It begins when his left foot comes down at WHEN.jump.lastLeftStep. From that second on, play it from the place where he is at exactly that second, and leave the king there: the man's way is in the recording. His last two steps get slower. His hips sink to 66 cm in .3 seconds, and his arms drop. Then the right leg drives him off, at .47 seconds, with his toes at the edge.

The recording ends when his left foot touches the other roof. From there he runs on at 4.71 meters a second, starting where his hips are, with the left foot down (.36 of a stride). If word 1 is not there yet, the first try runs on, with his left leg in front. He is now about a meter behind the place the game thinks. Keep that difference until the scene ends, or he jumps forward in one picture. In the two steps before the edge, hold the standing shoe on its spot, and let no shoe sink into the stone.

Check it at crouch. Red must be deep in his knees while blue floats up standing straight. measure must say hips down to about 66 cm. Blue's never go under 93.

Copy prompt
Hang Time
He floats at the top

His leap is honest, and over before you can enjoy it: .83 seconds. Hang time is an old cheat in games and cartoons. Near the top of a jump, gravity gets weaker, and he seems to hang there for a moment. Nobody notices the cheat, but everybody feels it.

Do it only while he is in the air, between the push of his right foot and the touch of his left. He leaves the roof going up at 3.95 meters a second. While he goes up or down faster than 2.4 meters a second, gravity stays normal, 9.81. Below that it gets weaker softly, and under 1.4 it is only 4.7. So he leaves and lands exactly as hard as before, and only the top is stretched. The flight becomes 1.23 seconds long, and the top rises from 1.75 to 1.94 meters, measured at his hips. Forward he keeps his 4.1 meters a second, so he lands 1.6 meters further.

Slow the recording down by the same amount as gravity at that moment. Then the poses fit the height: quick at the start and the end, slow around the top, where he holds his widest pose. Everything after the touch comes later and further away, and he runs on from there, now about 1.2 meters behind the place the game thinks.

If word 7 is off, do nothing here. Check it at top. Red must hang high and stretched out in most of the pictures, while blue goes up, comes down and is back on the roof in the last two. measure must say hips up to about 194 cm.

Copy prompt
Landing Recovery
His knees take the landing

He falls from two meters and runs on in the same picture, as if he weighed nothing. Landing recovery means: the knees give way, the back bends, the arms fall, and only then he comes up again into the run.

Landing in src/recordings.js is a real man who lands low and runs on. Play it from the moment his left foot touches, from the place where he touches. His hips sink from 85 to 60 cm in .15 seconds. His left foot stands for .33 seconds and does not move. His right foot comes through and stands from .2 to .45. After .525 seconds his left foot comes down again, 1.84 meters further on, and he runs. He loses speed when he lands and gets it back. Do not smooth that away, it is what makes him heavy.

Hold both shoes on their spots while they stand, and fade the correction out in .15 seconds when they lift. Begin the run with his left foot, at .36 of a stride, and keep the new difference to the place the game thinks he is at, now about 1.8 meters.

If word 7 is off, play this after the first try's jump. Check it at landing, which finds the touch by itself. Red must fold up low, with one knee almost on the stone, while blue simply trots on. measure must say hips down to about 60 cm, and less than 3 cm of sliding.

Copy prompt
Motion Warping
The dive moves to fit the rail

There is a low rail in his way, and all he knows is his one jump. DiveRoll is a recording of a man who dives and rolls, but he had no rail. Played as it is, his arms and head go straight through ours. Motion warping means: bend a recording until it fits, but only where nobody can tell.

Start it in the scene rail at WHEN.rail.lastLeftStep, from the place where he is. The steps before the dive stay as recorded, or his feet slide. The roll after it stays too, or his hands slide. In between he touches nothing, so only the flight may change. It goes from .442 seconds, when his right foot leaves the ground, to .802, when his palms touch. Stretch it from .36 to .56 seconds. Send him further, so that his palms come down 1 meter behind the rail, and higher: let his hips fly the arc that real gravity gives in .56 seconds. The poses stay the recorded ones, only evenly slower. Everything after it moves on by the same way and the same time.

When the recording ends, his left foot is down. He runs on from there (without word 1 the first try runs on, with his left leg in front) and keeps the difference to the place the game thinks he is at.

Check it at rail. Red goes over it head first, with air under him, and rolls behind it. Blue floats over it standing up. measure must say that the nearest part of him stays about 10 cm away from the rail. In the roll his fingers still press into the stone, and his stiff cape and feathers go through it. That is fine until words 12 and 4.

Copy prompt
Surface Normal
The wall becomes his floor

At the wall he goes up like a balloon, standing straight, treading air. The surface normal is the direction that points straight out of a surface. On a floor it points up. On a wall it points sideways. Tell his body that "up" now means "away from this wall", and the same run becomes a wall run.

In the scene wall, the wall is on his right, and WALL.normal points away from it. The course already carries his hips up and along it, 67 cm away from the stone. Between WHEN.wall.off and WHEN.wall.on, tilt his whole body around his hips, 52 degrees away from the wall. Not the full 90, because his weight still pulls him down. Turn his feet the other 38, so his soles lie flat on the stone. Play the recorded Run here in any case, even if word 1 is off, and hold the ball of every standing shoe on one spot of the wall, the place where it is in the middle of that step. A foot on its way stays 4 cm away from it.

At WHEN.wall.kick his left foot pushes off. From there play SideFlip from the place where he is, but with his own place back at height 0: the recording already begins with his hips 2.2 meters up. It throws him over sideways and drops him on his right foot. Hold the left shoe on the wall until .105 seconds, and keep the right one out of it, because it goes 13 cm in by itself. When it ends, his right foot is down (.86 of a stride), and he runs on, with word 1 or with the first try.

Check it at wall. Red must run on the wall with his head out over the roof, while blue rides an invisible elevator. measure must say less than 3 cm of sliding, and nothing in the wall.

Copy prompt
Hand IK
His palms reach the ground

On the open floor he should do a round-off and a backflip. Backflip is a recording of a real man, but he had longer arms. Our king would stand on air, with his palms 12 cm above the stone. IK is short for inverse kinematics: you say where the hand must be, and the computer bends shoulder and elbow until it is there.

First play the recording in the scene floor, from WHEN.floor.lastLeftStep and from the place where he is. It ends in a crouch, and he stays there. Take a strip now, so that you see his palms float. Then open his hands, which are fists in the recording (turn zero is an open hand), and put them down. The right palm stands from .335 to .455 seconds, the left from .480 to .600. Choose one spot for each hand, under the place where the recording has it in the middle of that time, and hold the hand there with king.reach. The wrist is 7.8 cm above the floor, the palm faces down, and the hand points 30 degrees lower than flat, while the fingers bend back and lie on the stone. So he stands on the front of his palm. Let the hand travel there and away again in .09 seconds.

His arms alone are too short, so also sink his hips by up to 12 cm, softly, over about .27 seconds before and after the time between the two hands. Keep his shoes out of the ground meanwhile, and let them move softly, or a toe jerks.

If he dives over the rail already, do the same for those two hands, and let the fingers open upward as they leave the stone. Check it at hands. Each palm must sit on its own shadow. measure must say about 2 cm for both palms. The recording alone has 12 and 13.

Copy prompt
Inertialization
One move melts into the next

When he reaches blue, the run is cut off, and in the next picture he simply stands there. Inertialization means: at the change, measure how far the old pose is from the new one, and how fast that difference was changing. Then play only the new movement, and add the leftover on top while it dies away. He keeps his swing, and nothing jumps.

The new movement is Strike, a real staff fighter. Start it in the scene fight at WHEN.fight.lastRightStep, from the place where he is, and play it up to windsUp: he takes a wide guard. Until word 14 exists, freeze his body there and let only his arms swing, like in the first try's attack, with the staff above the stone. He hits only air, half a meter too short. That is right for now. Put the end of the swing, .35 seconds later, into hitAt.

The leftover is a turn for every bone and a distance for hips and staff, seen from the place where the recording begins. It dies away on a soft curve: .4 seconds in the legs, .46 in the upper body, .5 for the staff, .55 for the hips. Its speed dies in .2. His right foot stands on its spot until 1.2 seconds, the left from .333 on. If the right shoe arrives somewhere else, let it step there in .25 seconds. Where a leg is too short, his hips may sink, but not under 80 cm. A foot on its way stays 4 cm above the stone.

Do the same at his other changes: into the jump, into a trick, and back into the run. When he lands, forget how fast he was falling, or his shoes go into the roof. Check it at guard. Red must brake through several different poses into his guard. The biggest jump was over 70 cm. It must be under 20.

Copy prompt
Kinetic Chain
The swing starts at his foot

He hits with his arms only, while his body stands there like a coat rack. In a real strike the power starts in the legs and runs up through the body: hips, chest, shoulder, elbow, hand, staff. Each part starts later and gets faster than the one before. That is the kinetic chain, and it is why a whip cracks.

Let him play the whole Strike. He winds up at .92 seconds, turned away from blue. Then his hips swing around by half a turn, and he hits at 1.84. The order you should find, in how fast each part turns: his hips are fastest about .16 seconds before the hit, his upper arm .11, his forearm .06, his hand .04, and the end of the staff comes last. If your own character has no recording, build it in this order.

Then make the hit hard. At the moment of the hit, stop him for .085 seconds, as if the staff got stuck, and only then let him follow through. Set hitAt to WHEN.fight.lastRightStep plus 1.84, so everything else knows when it happens. Hold his feet on their spots: right until 1.2 seconds and again from 1.833, left from .333 on.

If word 13 is off, cut from the run into the guard and strike anyway. Check it at swing. Red must turn his back, unwind with his whole body, and reach blue's ribs with the staff in the seventh picture. No foot slides more than 5 cm.

Copy prompt
Active Ragdoll
The body folds around the blow

The staff hits blue, and nothing happens. A ragdoll is a body of weights tied together. It falls by itself, but like wet laundry. An active ragdoll still has muscles, and they pull him toward the way a real man falls.

src/weights.js has the body, 23 weights with joints and a floor, still limp. In src/blue.js, .085 seconds after hitAt, build it from the pose he has. Give every weight a speed: 3.4 meters a second up, and 8.4 along red's way, 22 degrees to red's right. Multiply the 8.4 by 1.55 for the hips, 1.75 spine, 1.05 chest, .95 thighs, .8 arms, .6 neck, .5 head, .4 forearms and shins, almost nothing for hands and feet.

For the muscles, play Fall from its beginning, turned the way he stood, and take placesOf(king) as the goal, laid on the falling body with bestTurn over all 23 weights. Pull every weight to its goal like a spring with so much brake that it never swings back. The spring swings at 4 (radians a second) at the blow, when he is stunned, and at 15 after .3 seconds, a third less in the arms. Never pull harder than 260. After about one second let the muscles go, so that his legs sink to the ground.

Most important: in every step, take the total push and the total turn out of all pulls together. Muscles can only bend him. If they also push him, he flies up like from a trampoline. Step it 960 times a second, then wear it. He lets go of his staff. Cape, feathers and tail lie on the stone, not in it. If word 14 is off, the staff never reaches him, so he stays standing.

Check it at blow. Blue must fold up, fly backward, land on his back and slide to a stop. Nothing may twitch or sink into the ground.

Copy prompt