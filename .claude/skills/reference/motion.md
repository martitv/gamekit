# Motion references

- **Fancy moves need one before they are animated**: attacks, techniques, what a boss or creature does, acting. Tickets for them carry `area:animation`, and `gk land` asks above T0 which footage it was. Small things (picking up, a nudge, an idle) need none.
- **Generated clips overdo it** unless told not to. Prompt one plain action, its weight and its contacts, fixed camera, no flourish. Take timing and weight from it, not the show.

- Real footage (`video-watch`, cut to a short local file) or a generated clip through fal.ai from the accepted picture of the character (`fal-ai-generation`: needs a key and a yes). Real footage for weight and contacts of a real animal or person, generated for a body nobody has filmed; both side by side is best.
- One fixed camera that shows limbs and contacts: start pose, action, contact, recovery. Settle the first frame as a still before a video job.
- Look at each take frame by frame: contacts, support changes, impossible joints, things passing through each other, camera movement, loop seam. A finished job proves none of it.
- Event times in seconds and frames go in the section.
- Same motion on another body: the accepted video is the motion source, the accepted image the appearance source, camera and timing stay. Never make the action again from text. Creature to human: write which limb takes which contact.
- Generated footage is not mocap data. Keep the original when you trim. A cleaner new take does not replace an accepted one.
