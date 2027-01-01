# Share a collection

Which plugins would you miss? A collection is 4 to 12 of them, each with a sentence that says what it does for you. It gets [a page](https://khosla.dev/pi-roam-plugins/collections) with your name on it, and others can take it into their own Pi.

It can be **your own setup**, with a picture and how you use it, or **plugins for one thing**, such as working from a phone.

**[Share yours →](https://github.com/gvkhosla/pi-roam-plugins-community/issues/new?template=collection.yml)**

1. **Fill in the form.** Or let your Pi do it with you: copy the text under [Share your own](https://khosla.dev/pi-roam-plugins/collections#share).
2. **Wait a minute.** A reply tells you if something has to change.
3. **Somebody looks at it.** Then it goes online, usually within about two hours.

## A good one

```json
{
  "title": "From your phone",
  "line": "Your agents keep working at home. You look in from the sofa or the train.",
  "by": "your-github-name",
  "use": "I start long jobs at night and read what came of them on the train. On weekdays I hardly open the laptop before ten.",
  "plugins": [
    { "key": "LEUNGUU/pi-pocket", "why": "Your sessions become a chat list, with everything in reach of your thumb." },
    { "key": "Lamer217/pi-roam-web-push", "why": "Your phone tells you when an agent is done, failed or has a question." },
    { "key": "geronimi73/pi-roam-tinyasr", "why": "Speak instead of typing. Your voice becomes text on the phone itself." },
    { "key": "j10t-dev/roam-phone-upload", "why": "Take a photo with your phone, and it lands in the message on your computer." }
  ]
}
```

**Say what you get, not what it is.**

| Not so good | Better |
| --- | --- |
| A notification plugin with Web Push support. | Your phone tells you when an agent is done, failed or has a question. |
| The best theme ever! | Rounded islands on a black frame, with 102 themes to go with them. |
| Useful for developers. | Point at a line of code and read in a sentence what it does. |

- **Fewer is better.** Five to eight that belong together.
- **Put them in order:** the one to start with comes first.
- **Say the catch** if there is one: “The controls need Spotify Premium.”
- **Only what you know.** Share plugins you use yourself.

## What is checked

- Every plugin is [on the map](https://khosla.dev/pi-roam-plugins), and none is in it twice.
- The title has at most 48 characters, the line under it 100, each sentence 90, and how you use it 600.
- Plain words: no links, HTML, Markdown or emoji.
- At most half of the plugins are your own.
- It is in your own name, and not nearly the same as another collection.

A plugin that leaves the map leaves the collections too, by itself.

**Before you share a picture,** look at it once more: no names, mails, keys or private work. Everybody can see it.

## With git

Add `collections/your-title.json` and open a pull request. Check it first with `python3 collection.py collections`. For a picture, drop it into the pull request, and put the address it gets (`https://github.com/user-attachments/assets/…`) into `"picture"`. `use` and `picture` can be left out.

To change yours later, edit its file. To take it off, delete the file or open a post.

## For those who look after this

Read the post and every sentence in it, look at the picture, open the plugins. If all is well, give the post the label `accept`: a program checks it once more, writes the file and closes the post. Nothing goes online without that label or a merged pull request.
