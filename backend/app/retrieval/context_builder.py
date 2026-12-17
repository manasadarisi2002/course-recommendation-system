def build_context(courses):

    context_parts = []

    for index, course in enumerate(
        courses,
        start=1
    ):

        context_parts.append(
            f"""
Course {index}

Course ID:
{course.get("id", "")}

Title:
{course.get("title", "")}

Provider:
{course.get("provider", "")}

Domain:
{course.get("domain", "")}

Level:
{course.get("level", "")}

Duration:
{course.get("duration", "")}

Skills:
{course.get("skills", "")}

Career Paths:
{course.get("career_paths", "")}

Prerequisites:
{course.get("prerequisites", "")}

Description:
{course.get("description", "")}

Course URL:
{course.get("url", "")}
"""
        )

    return "\n".join(context_parts)